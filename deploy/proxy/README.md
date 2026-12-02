# Front proxy for previewer.iswe.co.zm

HTTPS for the Previewer ends at nginx in the **pve01 proxy container (CT 100, 192.168.11.101)**,
which forwards plain HTTP to VM 132 (192.168.11.105:80, Traefik). Reach it with
`ssh pve01`, then `sudo pct exec 100 -- <command>`.

| Name | nginx site on CT 100 | Certificate |
| --- | --- | --- |
| `previewer.iswe.co.zm` (dashboard) | `previewer.iswe.co.zm` (made by the provisioning portal) | `previewer.iswe.co.zm`, webroot, renews by itself |
| `*.previewer.iswe.co.zm` (previews) | `previewer-wildcard.iswe.co.zm` = [previewer-wildcard.nginx](previewer-wildcard.nginx) | `previewer-wildcard`, DNS-01, **renew by hand** |

DNS (SiteGround): `previewer` and `*.previewer` A records → 41.173.40.251.

The VM must trust the proxy's `X-Forwarded-Proto`: `TRUSTED_PROXY_IPS=192.168.11.101/32` in
`/opt/previewer/.env` (otherwise Odoo previews build `http://` links).

## Renewing the wildcard certificate (every ~60 days; it lasts 90)

SiteGround has no API, so each renewal needs a new TXT record:

1. Start the renewal; it waits up to an hour for the record:

   ```bash
   ssh pve01 'sudo pct exec 100 -- sh -c "PREVIEWER_ACME_WAIT=3600 setsid nohup certbot renew --cert-name previewer-wildcard --force-renewal > /root/previewer-wildcard-certbot.log 2>&1 < /dev/null & sleep 20; cat /root/previewer-wildcard-txt.txt"'
   ```

2. At SiteGround, set the TXT record `_acme-challenge.previewer` to the value it printed
   (replace the old value).
3. Within a few minutes certbot finishes and reloads nginx. Check:

   ```bash
   ssh pve01 'sudo pct exec 100 -- certbot certificates --cert-name previewer-wildcard'
   ```

The unattended `certbot renew` timer also tries this certificate, but its hook
(`/usr/local/sbin/previewer-wildcard-dns-auth`) gives up after 60 seconds so it never holds up
the other sites' renewals. The expiry date shows in `certbot certificates`.
