<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Proxy and wildcard certificate

HTTPS for the Previewer does not end on the VM. It ends at nginx in the proxy
container **CT 100 on pve01**, which forwards plain HTTP to port 80 of VM 132,
where Traefik sends each host to the dashboard or to the right preview. This
page describes that set-up and how to renew the wildcard certificate the
previews use, which is a **manual** job every two months or so.

The files that describe the proxy side are in the repository under
`deploy/proxy/`: `README.md` and `previewer-wildcard.nginx`. They are a record
of what is on CT 100; nothing deploys them automatically.

## How a request arrives

```text
browser ── https://payroll-v18.previewer.iswe.co.zm ──►  DNS (SiteGround): *.previewer A record ─► pve01
   │
   ▼
nginx on CT 100 (pve01)
   site previewer-wildcard.iswe.co.zm   certificate previewer-wildcard  (*.previewer.iswe.co.zm)
   site previewer.iswe.co.zm            certificate previewer.iswe.co.zm (dashboard)
   │  plain HTTP, Host kept, X-Forwarded-Proto: https, X-Forwarded-For, X-Real-IP
   ▼
VM 132 port 80 ─► Traefik  (trusts X-Forwarded-Proto only from TRUSTED_PROXY_IPS)
   ├─► previewer.iswe.co.zm          ─► app
   └─► <project>-<branch>.previewer… ─► forward-auth on app ─► pv-<build id> (Odoo)
```

| Part | Where | Notes |
| --- | --- | --- |
| DNS | SiteGround | A records `previewer` and `*.previewer` under `iswe.co.zm`, both to pve01's public address. SiteGround has no API, which is why the wildcard certificate is renewed by hand |
| Dashboard site | CT 100, nginx site `previewer.iswe.co.zm` | Made by the provisioning portal. Certificate `previewer.iswe.co.zm`, HTTP-01 (webroot), **renews by itself** |
| Previews site | CT 100, nginx site `previewer-wildcard.iswe.co.zm` (`/etc/nginx/sites-available/`) | Copy of `deploy/proxy/previewer-wildcard.nginx`. `server_name *.previewer.iswe.co.zm`. An exact name wins over a wildcard in nginx, so the dashboard keeps its own site |
| Wildcard certificate | CT 100, certbot name `previewer-wildcard` | Covers `*.previewer.iswe.co.zm`. DNS-01, **renewed by hand**. The current one expires on **2 March 2027** |
| VM | VM 132, Traefik on port 80 | `TLS_ENABLED=false`, `PUBLIC_HTTPS=true`, `TRUSTED_PROXY_IPS` = the proxy's address |

To run a command on CT 100, SSH to pve01 and use `pct exec`:

```bash
ssh pve01 'sudo pct exec 100 -- <command>'
```

`pve01` here is your SSH alias for the Proxmox host; the connection details
are with the server admins.

## The previews' nginx site

`previewer-wildcard.nginx` has two server blocks:

| Block | Does |
| --- | --- |
| Port 80 | Serves `/.well-known/acme-challenge/` from `/var/www/letsencrypt`; redirects everything else to `https://` |
| Port 443 (`ssl http2`) | Uses `/etc/letsencrypt/live/previewer-wildcard/`; TLS 1.2 and 1.3; sends `Strict-Transport-Security` (1 year) and `X-Content-Type-Options: nosniff`; gzip on; uploads up to 100 MB; read and send timeouts of 720 seconds (long Odoo requests); passes WebSocket upgrades; forwards to VM 132 port 80 with `Host`, `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto: https` and `X-Forwarded-Host` |

Logs on CT 100: `/var/log/nginx/previewer-wildcard.access.log` and
`/var/log/nginx/previewer-wildcard.error.log`.

To change the site, edit the file in the repository first, then copy it to
CT 100, test and reload:

```bash
ssh pve01 'sudo pct exec 100 -- nginx -t'
ssh pve01 'sudo pct exec 100 -- systemctl reload nginx'
```

## Why the VM must trust the proxy

Traefik on the VM replaces any `X-Forwarded-Proto` header from a sender it
does not trust. If it did that to the proxy's `X-Forwarded-Proto: https`,
the previews would believe they were reached over plain HTTP: Odoo would build
`http://` links and redirects, and some pages would break or loop.

Three settings in `/opt/previewer/.env` make it work:

| Setting | Value | Effect |
| --- | --- | --- |
| `TLS_ENABLED` | `false` | Traefik listens on port 80 only and does not request certificates (`docker-compose.prod.yml` is not used) |
| `PUBLIC_HTTPS` | `true` | The Previewer builds `https://` links, OAuth callback URLs and preview-pass redirects, and marks its cookies Secure |
| `TRUSTED_PROXY_IPS` | the proxy container's address, as `<address>/32` | Passed to Traefik as `--entrypoints.web.forwardedHeaders.trustedIPs`. With the default (`127.0.0.1/32`) the proxy is not trusted |

After changing any of them, recreate the stack
(`sudo docker compose -f docker-compose.yml up -d` in `/opt/previewer`) and
**rebuild** the previews that were already running: a preview keeps the
settings it started with.

## Renewing the wildcard certificate

A wildcard certificate can only be proven through DNS (the DNS-01
challenge): Let's Encrypt asks for a TXT record `_acme-challenge.previewer`
with a value that changes every time. SiteGround has no API, so a person has
to set the record during each renewal.

The certificate lasts 90 days. Renew it about every 60 days. If it lapses, the
dashboard keeps working (it has its own certificate) but **every preview**
shows a certificate error.

The unattended `certbot renew` timer on CT 100 also tries this certificate.
Its hook, `/usr/local/sbin/previewer-wildcard-dns-auth`, waits only 60 seconds
for the TXT record, then gives up so it never holds up the other sites'
renewals. So the automatic attempt always fails for this certificate, and the
manual renewal below is always needed.

### Before you start

- You need SSH to pve01 with sudo, and a login to the SiteGround DNS editor
  for `iswe.co.zm`.
- Allow about 15 minutes. The renewal waits up to **one hour** for the TXT
  record, so there is time, but do it in one sitting.
- Check the current expiry date:

    ```bash
    ssh pve01 'sudo pct exec 100 -- certbot certificates --cert-name previewer-wildcard'
    ```

### Step by step

1. **Start the renewal in the background on CT 100.** It runs detached
   (`setsid nohup`), so a dropped SSH session does not stop it. After 20
   seconds the command prints the TXT value to set:

    ```bash
    ssh pve01 'sudo pct exec 100 -- sh -c "PREVIEWER_ACME_WAIT=3600 setsid nohup certbot renew --cert-name previewer-wildcard --force-renewal > /root/previewer-wildcard-certbot.log 2>&1 < /dev/null & sleep 20; cat /root/previewer-wildcard-txt.txt"'
    ```

    `PREVIEWER_ACME_WAIT=3600` tells the hook to wait up to 3600 seconds for
    the record instead of 60. The hook writes the value it needs to
    `/root/previewer-wildcard-txt.txt`.

    If nothing is printed, wait a few seconds and read the file again:

    ```bash
    ssh pve01 'sudo pct exec 100 -- cat /root/previewer-wildcard-txt.txt'
    ```

2. **Set the TXT record at SiteGround.** In the DNS zone of `iswe.co.zm`,
   find the TXT record `_acme-challenge.previewer` (full name
   `_acme-challenge.previewer.iswe.co.zm`) and replace its value with the one
   printed in step 1. Do not add a second record next to the old one; replace
   the old value.

3. **Optional: check that the record is visible.** From any machine:

    ```bash
    dig +short TXT _acme-challenge.previewer.iswe.co.zm
    ```

    It should show the new value. It can take a few minutes to appear.

4. **Wait for certbot.** Within a few minutes of the record appearing, the
   hook sees it, Let's Encrypt checks it, certbot saves the new certificate
   and reloads nginx. Follow it in the log:

    ```bash
    ssh pve01 'sudo pct exec 100 -- tail -n 30 /root/previewer-wildcard-certbot.log'
    ```

5. **Check the new expiry date:**

    ```bash
    ssh pve01 'sudo pct exec 100 -- certbot certificates --cert-name previewer-wildcard'
    ```

    The expiry should now be about 90 days away.

6. **Check from a browser** that a preview opens without a certificate
   warning, for example the friendly link of any running branch.

7. **Write down the next renewal date** (about 60 days from now) where the
   team will see it, and update the expiry date in this page and in
   [Getting started by job](Docs-Getting-Started#server-admins-look-after-the-vm).

### If the renewal fails

| What you see | Cause and fix |
| --- | --- |
| Step 1 prints nothing, and the TXT file stays empty | certbot has not reached the hook yet, or failed before it. Read `/root/previewer-wildcard-certbot.log` on CT 100 |
| The log says the challenge failed or the record was wrong | The TXT value was mistyped, an old value was left in place, or SiteGround had not published it yet. Run step 1 again: each attempt needs a **new** value |
| The hour ran out | The hook gave up waiting. Run step 1 again and set the new value |
| Let's Encrypt refuses with a rate limit | Too many attempts in a short time. Wait and try later; the old certificate keeps working until its expiry date |
| Renewed, but browsers still see the old certificate | nginx was not reloaded: `nginx -t`, then `systemctl reload nginx` on CT 100 |

> [!NOTE]
> **What is on CT 100 and not in the repository**
>
> The hook `/usr/local/sbin/previewer-wildcard-dns-auth`, certbot's renewal
> configuration for `previewer-wildcard` and the TXT file are on CT 100
> only. This page describes them as `deploy/proxy/README.md` does; their
> contents were not checked.

## The dashboard certificate

`previewer.iswe.co.zm` has its own certificate, proven over HTTP
(`/.well-known/acme-challenge/` on port 80), and the normal certbot timer
renews it without help. Nothing needs doing unless the timer itself is
broken, which would show on the other sites of the proxy too.
