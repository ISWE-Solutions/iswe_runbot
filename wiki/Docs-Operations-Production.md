<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# The production server

This page is for whoever looks after the Previewer server: where it runs, which
containers make it up, and what lives where on disk. You need SSH access to
the VM, with your own key and sudo, for everything in the Operations section.

No passwords, tokens, keys, addresses or ports are written here. They live in
the server's `.env` file and with the server admins.

## At a glance

| What | Where |
| --- | --- |
| Address | <https://previewer.iswe.co.zm> (dashboard), `https://<project>-<branch>.previewer.iswe.co.zm` (previews) |
| Server | VM 132 `ubuntu-previewer` on the Proxmox host pve01, Ubuntu, with Docker and the Compose v2 plugin |
| Code | `/opt/previewer`. **Not** a Git checkout: the file `REVISION` holds the commit that is running |
| Settings and secrets | `/opt/previewer/.env`, the server's own copy. Never copy it into chats or tickets |
| Data | `/srv/previewer` (`DATA_DIR`): Git mirrors, exported build code, Odoo filestores, logs, backups |
| Databases | Postgres 16 in Docker, in the named volume `previewer_pgdata`: the app database and one database per preview |
| HTTPS | Ends at nginx in the proxy container CT 100 on pve01, which forwards plain HTTP to the VM's port 80. See [Proxy and wildcard certificate](Docs-Operations-Proxy-And-Certificate) |
| Updates | `/opt/previewer/scripts/update.sh`, logged to `/opt/previewer/update.log`. See [Deploying updates](Docs-Operations-Deploying) |

> [!WARNING]
> **pve01 sometimes stalls**
>
> The pve01 host can stall for minutes at a time, which drops SSH sessions.
> Start anything that takes more than a minute (updates, large copies,
> certificate renewals) under `nohup` or `setsid`, and watch its log, so a
> dropped session does not kill it half-way.

## Running Compose on the server

Always run Compose from `/opt/previewer`, with sudo, and with **only the main
file**:

```bash
cd /opt/previewer
sudo docker compose -f docker-compose.yml ps
sudo docker compose -f docker-compose.yml logs --tail 100 worker
```

There are three Compose files in the repository. Only one belongs on the
server:

| File | Use | On the server |
| --- | --- | --- |
| `docker-compose.yml` | The production-shaped stack: six services (five, plus the optional `ollama`), two networks, one volume | **Always**, named with `-f` |
| `docker-compose.override.yml` | Developers' local override: mounts the source into the containers, turns on auto-reload, and starts `ollama` only with `--profile ai` | **Never**. `update.sh` deletes it on every run |
| `docker-compose.prod.yml` | HTTPS inside the stack (Traefik on port 443 with a Let's Encrypt wildcard certificate) | Not used: HTTPS ends at the pve01 proxy, so `TLS_ENABLED=false` |

Compose loads `docker-compose.override.yml` by itself whenever you run
`docker compose` **without** `-f`. Naming `-f docker-compose.yml` already
keeps it out. Deleting the file as well means that a `docker compose` typed
without `-f` cannot mount the source tree into the running containers by
mistake.

`update.sh` and `install.sh` add `docker-compose.prod.yml` only when `.env`
says `TLS_ENABLED=true`. With the production setting (`false`) they run
`docker compose -f docker-compose.yml`, the same as the commands on this page.

## Services and containers

The Compose project is called `previewer`, so its containers are named
`previewer-<service>-1`. The worker creates preview containers by itself;
they are not in the Compose file.

| Service | Container | Image | Does |
| --- | --- | --- | --- |
| `traefik` | `previewer-traefik-1` | `traefik:v3.6` | Listens on port 80, the only port the stack publishes. Routes the dashboard host to `app` and each preview host to its container. Writes its access log to `/srv/previewer/logs/traefik/access.log` |
| `socket-proxy` | `previewer-socket-proxy-1` | `tecnativa/docker-socket-proxy:0.3` | Read-only Docker API for Traefik (containers and networks, no POST) |
| `postgres` | `previewer-postgres-1` | `postgres:16` | The app database and every preview database. Started with `max_locks_per_transaction=1024` and `max_connections=300` |
| `app` | `previewer-app-1` | `previewer-app:latest`, built on the server | The dashboard on port 8000 (inside Docker only). Runs the database migrations and seeds on every start (`scripts/start-app.sh`) |
| `worker` | `previewer-worker-1` | the same image, `python -m previewer.worker` | Runs builds and scheduled tasks; the only service with the real Docker socket |
| `ollama` | `previewer-ollama-1` | `ollama/ollama:0.40.15` | The optional AI assistant's model server, on the control network only, memory capped at `AI_MEMORY_LIMIT`. See [Architecture](Docs-How-It-Works-Architecture#the-ai-assistant-optional) |
| (none) | `pv-<build id>` | `odoo:<version>` or `previewer-odoo:<version>-<hash>` | One running Odoo per preview |
| (none) | `pv-<build id>-init` | as above | One-off container that installs a build's database, then exits |

All six services have `restart: unless-stopped`, so they come back after a
reboot or a Docker restart. `postgres` and `app` have health checks; the
worker starts only once the app is healthy, and the app only once Postgres is.
`ollama` has no health check and waits for nothing.

Every container, including the previews, keeps at most three 10 MB files of
Docker output (`json-file`, `max-size 10m`, `max-file 3`). The Compose file
sets this for the six services, the worker sets it on each preview, and
`/etc/docker/daemon.json` sets the same default for anything else.

How the parts talk to each other, the two networks and why previews are kept
off the control network: [Architecture](Docs-How-It-Works-Architecture).

### The AI assistant on the server

The `ollama` service has no Compose profile in `docker-compose.yml`, so
`update.sh` and `docker compose -f docker-compose.yml up -d` start it with
the rest of the stack. The first time, Docker pulls its image (about 3.4 GB,
according to the comment in `docker-compose.override.yml`). A running
container does not mean the assistant is on: it stays off until someone
switches it on under **System → AI assistant**, and the model is downloaded
only when someone presses **Download model** there.

```bash
cd /opt/previewer
sudo docker compose -f docker-compose.yml ps ollama
sudo docker compose -f docker-compose.yml logs --tail 100 ollama
```

To give it a different memory cap, set `AI_MEMORY_LIMIT` in `.env` and run
`sudo docker compose -f docker-compose.yml up -d`. To switch the assistant
off, use the System tab; stopping the container instead only makes
**Explain this failure** answer "Cannot reach Ollama at …".

## What lives where

### `/opt/previewer` (code)

| Path | What | Kept by `update.sh` |
| --- | --- | --- |
| Everything from the repository | Replaced on every update with the files of the target commit | No: overwritten, and files not in the commit are deleted |
| `.env` | Settings and secrets of this server | Yes |
| `REVISION` | Full SHA of the commit that is running, written after a healthy update | Yes |
| `*.log` (`update.log`) | Output of every `update.sh` run, appended | Yes |
| `docker-compose.override.yml` | Must not exist | Deleted on every run |

> [!CAUTION]
> **Do not keep your own files in `/opt/previewer`**
>
> `update.sh` copies the new code over `/opt/previewer` with
> `rsync --delete`. Anything that is not in the repository and not listed
> above is deleted, including a `.env.bak`, a `nohup.out` or a dump you
> left there. Keep copies of `.env` and manual backups somewhere else (for
> example `/srv/previewer/backups/` for dumps, and with the server admins
> for `.env`).

### `/srv/previewer` (data)

`DATA_DIR` is mounted at the same absolute path in the app, the worker and on
the host, so paths the worker hands to Docker work on the host too.

| Folder or file | Contents | If lost |
| --- | --- | --- |
| `backups/` | The daily dump of the app database, `previewer-YYYY-MM-DD.sql.gz`, 14 days by default | Your only copy of the configuration, unless copied off the server |
| `repos/` | Bare Git mirrors of projects, dependencies and Enterprise | Fetched again from GitHub |
| `builds/<id>/` | Exported code and `odoo.conf` of each build | The build's preview cannot start; rebuild it |
| `filestore/<id>/` | Odoo attachments of each preview | Preview data, disposable |
| `checkouts/` | Shared read-only Enterprise exports | Made again by the next build |
| `templates/` | Filestores of the ready-made base databases | Made again on next use |
| `logs/<id>.log` | Build and runtime log of each build | The log on the build page is gone |
| `logs/traefik/access.log` | Traefik access log, read every 30 seconds for visits and emptied past 50 MB | Visit times start over |
| `cache/` | The worker's cached stats and access-log offset | Rebuilt |
| `ollama/` | The AI models Ollama downloaded (about 1 GB for the default model) | Press **Download model** again |
| `ai/` | Saved AI answers (`build-<id>.json`) and the last model download's progress (`pull.json`) | The answers are gone; **Ask again** on a build makes a new one |
| `worker.heartbeat` | Written by the worker every 10 seconds | Rewritten within 10 seconds |
| `letsencrypt/` | Created by `install.sh`; used only with `TLS_ENABLED=true` | Not used in production |

### Outside both folders

| What | Where |
| --- | --- |
| Postgres data (app database and every preview database) | Docker volume `previewer_pgdata`, under `/var/lib/docker/volumes/` |
| Images | Docker's image store: the official `odoo:18`, `odoo:19`, `odoo:20` images, `previewer-odoo:*` images built for projects with Python requirements, `previewer-app:latest`, and `ollama/ollama` for the AI assistant |
| Docker settings | `/etc/docker/daemon.json` |
| Journal size cap | `/etc/systemd/journald.conf.d/size.conf` |
| Swap | `/swapfile`, listed in `/etc/fstab` |

The host settings are described in
[Health, logs and housekeeping](Docs-Operations-Health-Logs-Housekeeping#host-tuning).

## Settings in `.env` that production depends on

These are the values that make the proxy set-up work. The full list is in
[Environment variables](Docs-Reference-Environment).

| Variable | Production value | Why |
| --- | --- | --- |
| `DOMAIN` | `previewer.iswe.co.zm` | Dashboard host; previews are `<project>-<branch>.<DOMAIN>` |
| `TLS_ENABLED` | `false` | Traefik serves plain HTTP; `docker-compose.prod.yml` is not used |
| `PUBLIC_HTTPS` | `true` | The Previewer builds `https://` links and sign-in callbacks and marks its cookies Secure |
| `TRUSTED_PROXY_IPS` | the pve01 proxy's address, as a `/32` | Traefik trusts the proxy's `X-Forwarded-Proto: https` and passes it on to the previews |
| `DATA_DIR` | `/srv/previewer` | The data folder above |
| `SECRET_KEY`, `ENCRYPTION_KEY`, `POSTGRES_PASSWORD` | secrets | The app and worker refuse to start with a missing or weak `SECRET_KEY`. `ENCRYPTION_KEY` decrypts every stored Git token and client secret: losing it means entering them all again |

A change to `.env` takes effect when the containers are recreated:

```bash
cd /opt/previewer
sudo docker compose -f docker-compose.yml up -d
```

Compose recreates only the services whose configuration changed. Previews
that were already running keep the settings they started with until they are
rebuilt.
