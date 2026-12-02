---
title: Running the server
covers:
---
This chapter is for whoever looks after the Previewer server: where it runs, how to update it, how HTTPS works, backups, and where to look when something breaks. You need SSH access to the server for most of it. No passwords, tokens or keys are written here; they live in the server's `.env` file and with the server admins.

## Where it runs

| What | Where |
| --- | --- |
| Server | VM 132 (`ubuntu-previewer`) on the Proxmox host pve01. SSH on port 22105 of `pve01.iswe.co.zm`, with your SSH key and sudo. |
| Code | `/opt/previewer`. It is not a git checkout: the file `REVISION` holds the commit that is running. |
| Settings and secrets | `/opt/previewer/.env`. Never copy it anywhere or paste it into chats. |
| Data | `/srv/previewer`: Git mirrors, exported build code, Odoo filestores, logs and backups. |
| Databases | Postgres in Docker. The Previewer's own database and one database per preview. |
| HTTPS | Ends at a proxy on pve01, which forwards plain HTTP to the VM (see below). |

The stack is Docker Compose with these services: `traefik` (routes the dashboard and every preview address), `app` (the dashboard), `worker` (builds and runs previews), `postgres` and `socket-proxy` (gives the worker limited access to Docker). Each preview is its own container next to them.

On the server, always run Compose from `/opt/previewer` with only the main file:

```bash
cd /opt/previewer
sudo docker compose -f docker-compose.yml ps
```

Never let `docker-compose.override.yml` exist on the server: it is the developers' local override and Compose would load it automatically. The update script deletes it every time.

## Updating

Updates come from the `odoo` branch of the `ISWE-Solutions/iswe_runbot` repository on GitHub. Developers push there; you run the update script on the server.

```bash
sudo /opt/previewer/scripts/update.sh
```

What it does:

1. Reads the target commit from GitHub and prints the running and target commits.
2. Stops with "Already up to date." if they are the same.
3. Stops if a build is running, because restarting the worker would fail that build. Wait and run it again.
4. Downloads the commit and replaces the code, keeping `.env`, `REVISION`, the logs and the data folder.
5. Rebuilds the images and restarts the stack. The database migrations run when the app starts.
6. Waits until the app reports healthy, writes the new commit to `REVISION`, and prints the command to roll back.

### Options

| Command | Effect |
| --- | --- |
| `update.sh` | The latest commit of the `odoo` branch. |
| `update.sh <ref>` | Another branch, a tag or a commit. This is also how you roll back. |
| `update.sh --force` | Runs even when already up to date or while a build is running (that build fails). Combine with a ref if needed. |
| `update.sh --help` | Shows the usage. |

If the repository is private, the script needs `GITHUB_TOKEN` (read access) in `.env`.

### Logs and long runs

Every run is appended to `/opt/previewer/update.log`. SSH to pve01 sometimes stalls for minutes, so start updates in the background and watch the log:

```bash
sudo nohup /opt/previewer/scripts/update.sh > /dev/null 2>&1 &
tail -f /opt/previewer/update.log
```

### Rolling back

At the end of a successful update the script prints "Roll back with: ..." with the previous commit. If the app does not become healthy, the script stops, leaves `REVISION` unchanged, and prints both the command for the app's logs and the rollback command. To roll back, run the script with the previous commit:

```bash
sudo /opt/previewer/scripts/update.sh <previous commit>
```

Roll back soon after a bad update. Migrations only move the database forward, so older code may not work with a database a newer version has changed; if in doubt, ask the developers.

## The front proxy and HTTPS

HTTPS for the Previewer ends at nginx in the proxy container on pve01 (CT 100, 192.168.11.101). It forwards plain HTTP to the VM's port 80, keeping the `Host` header, where Traefik sends each address to the dashboard or the right preview. Reach the proxy with `ssh pve01`, then `sudo pct exec 100 -- <command>`.

| Address | nginx site on CT 100 | Certificate |
| --- | --- | --- |
| `previewer.iswe.co.zm` (dashboard) | `previewer.iswe.co.zm` | `previewer.iswe.co.zm`, renews by itself |
| `*.previewer.iswe.co.zm` (previews) | `previewer-wildcard.iswe.co.zm` | `previewer-wildcard`, a wildcard certificate, **renewed by hand** |

DNS is at SiteGround: the `previewer` and `*.previewer` A records point to pve01's public address.

Because the proxy handles HTTPS, the VM's `.env` has `TLS_ENABLED=false` and `PUBLIC_HTTPS=true` (so links, sign-in callbacks and cookies use `https://`), and `TRUSTED_PROXY_IPS=192.168.11.101/32`. That last one lets Traefik trust the proxy's "this was HTTPS" header and pass it on to the previews. Without it, Odoo previews build `http://` links and some pages break.

### Renewing the wildcard certificate

A wildcard certificate can only be proven through DNS, and SiteGround has no API, so each renewal needs a new TXT record set by hand. The certificate lasts 90 days; renew it every 60 or so. Check the expiry date with step 4.

1. Start the renewal. It waits up to an hour for the DNS record and prints the value to set:

```bash
ssh pve01 'sudo pct exec 100 -- sh -c "PREVIEWER_ACME_WAIT=3600 setsid nohup certbot renew --cert-name previewer-wildcard --force-renewal > /root/previewer-wildcard-certbot.log 2>&1 < /dev/null & sleep 20; cat /root/previewer-wildcard-txt.txt"'
```

2. At SiteGround, set the TXT record `_acme-challenge.previewer` to the printed value, replacing the old value.
3. Within a few minutes certbot finishes and reloads nginx.
4. Check the new expiry date:

```bash
ssh pve01 'sudo pct exec 100 -- certbot certificates --cert-name previewer-wildcard'
```

The proxy's automatic renewal also tries this certificate, but gives up after 60 seconds so it never holds up the other sites. So the by-hand renewal is always needed. If it lapses, the dashboard keeps working but every preview shows a certificate error.

## Keeping disk and memory in check

Docker keeps everything until something removes it, so the Previewer and the server clean up after themselves:

| What would grow | What keeps it in check |
| --- | --- |
| Old builds, logs, Enterprise checkouts, base databases | The scheduled tasks on **System > Scheduled tasks** |
| Images the Previewer builds (Odoo with Python packages) | `prune_images`, every **Prune unused build images every (days)** |
| The old copy of the Previewer's own image after each update, unused build cache | `update.sh` prunes untagged images and build cache unused for 7 days after a healthy update (never volumes, never images in use) |
| Docker's own log of each container | At most 10 MB × 3 files per container (set on the containers and in `/etc/docker/daemon.json`) |
| Traefik's access log | Emptied once it passes 50 MB, right after the visits are read |
| Finished jobs | `cleanup_jobs` deletes them after 30 days |
| The system journal | Capped at 500 MB (`/etc/systemd/journald.conf.d/size.conf`) |

The VM also has a 2 GB swap file (`/swapfile`, used only under real memory pressure), so a memory spike slows the server down instead of killing a process. Docker runs with `live-restore`, so restarting Docker does not restart the containers.

The **Disk** card on **System** shows how full the disk is, with a **Docker** line for images, build cache and volumes. New builds pause by themselves when free space drops below **Pause new builds below this much free disk (GB)**.

## Backups

The worker backs up the Previewer's own database every day to `/srv/previewer/backups/previewer-YYYY-MM-DD.sql.gz`, and keeps them for the days set in **Keep app database backups for (days)** on **System > Settings** (14 by default). The **Scheduled tasks** tab shows whether the last `backup` run worked.

That database holds everything you set up: projects, branches, credentials (encrypted), settings and users. Preview databases are not backed up: they are disposable and any preview can be rebuilt.

Backups on the same disk do not survive losing the VM, so copy them off the server regularly. The encrypted values in a backup can only be read with the `ENCRYPTION_KEY` from `.env`, so keep a safe copy of `.env` with the server admins too.

To take a backup by hand, for example before a risky update:

```bash
cd /opt/previewer
sudo docker compose -f docker-compose.yml exec -T postgres pg_dump -U previewer previewer | gzip > /srv/previewer/backups/manual-$(date +%F).sql.gz
```

## Health check

`https://previewer.iswe.co.zm/health` answers without signing in. It returns JSON with:

- `db`: whether the app can reach its database;
- `queue`: the number of jobs per status;
- `worker`: whether the worker's heartbeat is fresh (under 60 seconds old), whether Docker is reachable, and how many jobs are running.

It answers 200 when the database is fine and 503 when not. A 200 with `"worker": {"ok": false}` means the dashboard works but nothing is being built. Use it for uptime monitoring. On the VM itself:

```bash
curl -s -H 'Host: previewer.iswe.co.zm' http://localhost/health
```

## Logs

| What | Where |
| --- | --- |
| Dashboard | `sudo docker compose -f docker-compose.yml logs -f app` |
| Worker (builds, scheduled tasks, alerts) | `sudo docker compose -f docker-compose.yml logs -f worker` |
| Traefik (routing) | `sudo docker compose -f docker-compose.yml logs -f traefik` |
| One build's log (also on its build page) | `/srv/previewer/logs/<build id>.log` |
| Preview visits | `/srv/previewer/logs/traefik/` |
| Updates | `/opt/previewer/update.log` |

Run the `docker compose` commands from `/opt/previewer`. Add `--tail 200` to see only the last lines.

## When something breaks

| Symptom | Where to look |
| --- | --- |
| The dashboard does not load | `/health`; `docker compose ps` (is `app` healthy?); the app logs. If only HTTPS fails, the proxy on pve01. |
| Nothing builds; jobs pile up in **Build queue** | The **Worker** card on System. If it is not responding: `sudo docker compose -f docker-compose.yml restart worker`, then the worker logs. Also check the disk warning. |
| Builds stay queued with a disk warning | Free disk is below the pause level. Delete old previews and failed builds; scheduled pruning also frees space. |
| Every build of a project fails at the start | The project's Git credential: **Recent jobs** (failed `sync`) and **Test** on **Git credentials**. |
| Enterprise builds fail | The Enterprise source and its credential on **Odoo versions**: press **Check**. |
| Previews show a certificate error | The wildcard certificate expired: renew it as above. |
| Previews open on `http://` links or redirect loops | `TRUSTED_PROXY_IPS` and `PUBLIC_HTTPS` in `.env`. Previews started before a fix keep their old settings until rebuilt. |
| A preview address shows "No preview at ..." | No branch uses that address; it was renamed or deleted. |
| Microsoft or GitHub sign-in fails | **System > Sign-in**: the status, the callback URL registered with the provider, and whether the client secret has expired. |
| No alert emails | **System > Mail** and **Send test email**; **System > Alerts** and **Send test**. The worker logs say why a channel was not sent. |
| Builds get killed or fail with memory errors | The **Previews** tab and the **Server** card; lower **Previews running at once** or **Memory overcommit**, or raise **Memory per build**. |

After the stack has been restarted by hand, check `/health` and the **System** page before telling the team it is fixed.
