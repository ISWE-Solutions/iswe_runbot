<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Troubleshooting

Symptoms, causes and fixes for the server side of the Previewer. Problems in
a project's own modules (XML, views, Python, missing dependencies) are
explained on each failed build's page; see
[Why a build failed, and module tests](Docs-Using-Failures-And-Tests).

Run the `docker compose` commands from `/opt/previewer`, always with
`-f docker-compose.yml`. Start long-running fixes under `nohup`: pve01 can
stall and drop SSH.

## First checks

Whatever the symptom, these three commands narrow it down:

```bash
curl -s -H 'Host: previewer.iswe.co.zm' http://localhost/health
cd /opt/previewer && sudo docker compose -f docker-compose.yml ps
df -h /srv/previewer
```

| `/health` says | Meaning |
| --- | --- |
| No answer at all | Traefik or the app is down. Look at `ps` |
| 503, `"db": {"ok": false}` | The app cannot reach Postgres |
| 200, `"worker": {"ok": false, "reason": "no heartbeat"}` | The worker has never written its heartbeat, or `/srv/previewer` is not mounted where it should be |
| 200, `"worker": {"ok": false, "age_seconds": …}` | The worker stopped writing its heartbeat more than 60 seconds ago: stopped, crashed or stuck |
| 200, `"docker_ok": false` | The worker runs but cannot reach Docker |
| 200, everything `ok` | The stack is fine; look at the specific build, preview or the proxy |

After any fix, check `/health` and the **System** page before telling the team
it works.

## The dashboard

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `https://previewer.iswe.co.zm` does not load, `/health` on the VM answers fine | The pve01 proxy, its dashboard site or DNS | Check nginx on CT 100 (`nginx -t`, its error log) and the DNS record. See [Proxy and wildcard certificate](Docs-Operations-Proxy-And-Certificate) |
| `/health` on the VM does not answer either | `traefik` or `app` not running | `sudo docker compose -f docker-compose.yml ps`; then `logs --tail 100 app` and `logs --tail 100 traefik`. `sudo docker compose -f docker-compose.yml up -d` starts what is missing |
| `app` restarts over and over; its log ends with `SECRET_KEY is not set (see .env.example)` or `SECRET_KEY is too weak…` | `.env` lost or damaged `SECRET_KEY` | Restore `.env` from the admins' copy. A new key signs everyone out but works; `ENCRYPTION_KEY` must never change |
| `app` restarts over and over; its log shows an Alembic error such as `Can't locate revision identified by '…'` | Code older than the database: a rollback past a migration | Roll forward again, or downgrade the database first: [Rolling back across a database migration](Docs-Operations-Deploying#rolling-back-across-a-database-migration) |
| `up -d` stops with `dependency failed to start` and `previewer-postgres-1 is unhealthy` | Postgres does not become healthy; the app and worker only start after it | `sudo docker compose -f docker-compose.yml logs --tail 100 postgres`. A full disk stops Postgres: see [Disk and memory](#disk-and-memory) |
| The app log shows Uvicorn's reloader starting (`--reload`), and the app restarts when files under `/opt/previewer/previewer` change | `docker-compose.override.yml` was loaded (a `docker compose` without `-f` while the file existed) | Delete the file, then `sudo docker compose -f docker-compose.yml up -d`. To confirm: `sudo docker inspect previewer-app-1 --format '{{range .Mounts}}{{.Source}} {{end}}'` lists `/opt/previewer/previewer` when the override is active |
| Sign-in with Microsoft or GitHub fails | Wrong callback URL, expired client secret, or a person not in the tenant or organisation | **System > Sign-in** shows each provider's status and the exact callback URL to register. See [Sign-in with Microsoft and GitHub](Docs-Administration-Sign-In) |
| Locked out: no admin can sign in with a password | Password forgotten, or the only account deactivated | `sudo docker compose -f docker-compose.yml exec app python -m previewer.cli create-user --email <address>` resets the password of that address and makes the account active again (or creates it). It prompts for a password of at least 8 characters |

## Builds

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Nothing builds; jobs pile up in **Build queue**; **Worker** card says **Not responding** | The worker stopped or hung | `sudo docker compose -f docker-compose.yml restart worker`, then `logs -f worker`. Builds in progress fail with `Worker restarted during the build`; rebuild them |
| Worker log: `Docker network previewer_previews is missing: run docker compose up -d with the current docker-compose.yml…` | The previews network was removed (for example by a `docker network prune` while no preview ran) | `sudo docker compose -f docker-compose.yml up -d` creates it again. The worker refuses to fall back to the control network on purpose |
| Builds stay **queued**; their log says `Waiting for disk space: <n> GB free, need <m> GB` | Free disk below **Pause new builds below this much free disk (GB)** | Free space: [Disk and memory](#disk-and-memory). The builds start by themselves within 5 minutes of space coming back |
| Builds stay queued, no disk message, worker responding | All build slots busy (**Builds at the same time**, default 3) | Wait, or raise the setting and restart the worker: the number of slots is read when the worker starts |
| A build failed with `Worker restarted during the build` | The worker restarted mid-build: an update with `--force`, a manual restart, or a crash | Rebuild. If nobody restarted it, look at `logs worker` for the crash |
| **Why it failed: Ran out of memory**, `Odoo was stopped by the memory limit (…)` | The install needed more than **Memory per build** (exit code 137) | Raise **Memory per build** on **System**, or install fewer modules or no demo data. Check the host still fits it (below) |
| **Why it failed: Took too long**, `The install did not finish within <n> minutes` | Very large install, or a step that hangs | Raise **Build time limit (minutes)**, or look for the step that hangs in the log |
| **Why it failed: Database ran out of lock memory** (`out of shared memory`) | Several big installs at once exhausted Postgres's lock table | The Compose file already sets `max_locks_per_transaction=1024`. Lower **Builds at the same time**, or raise the value in `docker-compose.yml` (a code change, deployed with `update.sh`) |
| **Why it failed: Preview did not start**, `Odoo installed, but the preview did not answer /web/login in time` | Odoo is slow to start (a busy host) or fails while starting | Read the end of the build log. If the host is busy, raise **Start-up check time limit (seconds)** |
| **Why it failed: Odoo only listens inside its container** | An Odoo configuration that listens on `127.0.0.1` | The Previewer's own `odoo.conf` sets `http_interface = 0.0.0.0`; a project that overrides it must not |
| Every build of one project fails at the start | Its Git credential cannot read the repository | Hint on the build page: "Open Administration → Git credentials, press Test on the credential…". Also look for a failed `sync` in **Recent jobs** |
| `Commit <sha> not found in the repository (force-pushed?)` | The branch was force-pushed after the build was queued | **Sync branches now** on the project, then **Rebuild** |
| Enterprise builds fail while Community builds work | The Enterprise source or its credential for that version | **Odoo versions**, press **Check** on the version |
| `Installing the Python packages failed: …` | A package in `requirements.txt` or `external_dependencies` does not install on the Odoo image | Read the pip error in the log; fix the package name or version in the project |

## Previews

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Every preview shows a certificate error; the dashboard is fine | The wildcard certificate `previewer-wildcard` expired | [Renew it](Docs-Operations-Proxy-And-Certificate#renewing-the-wildcard-certificate) |
| Previews redirect to `http://` links, loop, or lose their login | `TRUSTED_PROXY_IPS` or `PUBLIC_HTTPS` wrong in `.env` | Set them as in [Why the VM must trust the proxy](Docs-Operations-Proxy-And-Certificate#why-the-vm-must-trust-the-proxy), `up -d`, then **rebuild** the previews: a preview keeps the settings it started with |
| `No preview at <host>` (404) | No branch uses that address: renamed, deleted, or mistyped | Open the branch from the Board to get its current address |
| `Waking up…` that never finishes | Waking failed. The wake job's error is in **Recent jobs** | `Container pv-<id> no longer exists; rebuild the branch`: rebuild it. `Preview did not become healthy: …`: read the build log; the host may be out of memory |
| "Sign in and wake it" | A stale (stopped) preview; only signed-in users can wake it | Sign in to the dashboard and open the link again |
| All previews stop opening at once while the dashboard works | The app was briefly down: every preview request asks the app first (forward-auth) | Normal for a few seconds during an update. If it lasts, check `app` and `logs traefik` |
| Previews get killed, or builds fail with memory errors, under load | More previews and builds running than the host's memory holds | **Previews** tab and **Server** card on **System**; lower **Previews running at once** or **Memory overcommit**, or lower the memory per preview or build |
| The System page says `Only <n> fit: the Docker host has <x> GB…` | The settings promise more memory than the host has | Do what the message says: lower the number of previews, the memory per preview or build, or the builds at once. The Previewer already enforces the lower number |

## Disk and memory

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Banner `Disk <n>% full`; builds wait for disk space | Previews, images or build cache filled the disk | `sudo docker system df` and `sudo du -sh /srv/previewer/*` to see where. Delete unneeded previews and failed builds in the dashboard; `sudo docker builder prune -f` for build cache. Full steps: [When the disk fills up anyway](Docs-Operations-Health-Logs-Housekeeping#when-the-disk-fills-up-anyway) |
| Postgres stops or the app crashes with write errors | The disk is completely full | Free space as above, then `sudo docker compose -f docker-compose.yml up -d` and check `/health` |
| Large `/var/lib/docker/containers` | A container without a log cap | Every container should have 10 MB × 3. Check `/etc/docker/daemon.json`; containers created before the setting keep no cap until recreated |
| The server is very slow but nothing is killed | Memory pressure, using the 2 GB swap | Fewer previews running at once; see the **Server** card. Swap is the safety net, not capacity |
| Kernel OOM kills (`dmesg` shows `Out of memory: Killed process`) | Memory overcommitted beyond the swap | Lower **Memory overcommit** to 1 and **Previews running at once**; check that `/swapfile` is active (`swapon --show`) |

Do not run `docker system prune -a` or `docker image prune -a`: they remove
the Odoo images the Previewer keeps on purpose, and the next build of each
version has to pull them again.

## Updates

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `No .env in /opt/previewer: run scripts/install.sh first` | `.env` missing | Restore it from the admins' copy |
| `Cannot read <ref> from GitHub (no such branch/commit, or a private repo: set GITHUB_TOKEN)` | Misspelt ref, commit not pushed, private repository without a token, or no internet from the VM | Check the ref on GitHub; set `GITHUB_TOKEN` in `.env`; test `curl -sI https://api.github.com` on the VM |
| `Already up to date.` but you expected a change | `REVISION` already names that commit, or the commit was not pushed | Push it; or `--force` to rebuild the same commit |
| `<n> build(s) running; restarting the worker would fail them. Wait, or rerun with --force.` | Builds in progress | Wait and run again, or `--force` (those builds fail) |
| `The app is not healthy (<state>)` | The new code does not start: a failed migration, a missing `.env` setting, a bug | `sudo docker compose -f docker-compose.yml logs app --tail 100`, then roll back with the command printed under it |
| The script stopped during `build` (a pip or network error) | GitHub, PyPI or the Tailwind download unreachable, or a broken `requirements.txt` | The old containers are still running the old image, but the files in `/opt/previewer` are the new commit's. Rerun the update when the network is back, or roll back |
| SSH dropped during the update | pve01 stalled | If it was started with `nohup`, reconnect and `tail -f /opt/previewer/update.log`. If not, check `update.log` and `ps`, and run the update again |
| A file you kept in `/opt/previewer` is gone | `update.sh` uses `rsync --delete` | Keep your own files elsewhere: [What lives where](Docs-Operations-Production#what-lives-where) |

## Backups

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| **Scheduled tasks** shows `backup` failed with `postgres container not found on the previewer network` | Postgres down, or renamed outside Compose | `sudo docker compose -f docker-compose.yml up -d postgres` |
| `backup` failed with `pg_dump exited <code>: …` | The message after the code says why (often disk full) | Fix the cause; the next daily run makes a new dump |
| No new file in `/srv/previewer/backups/` for days | The worker is down, or the task keeps failing | `/health` and **System > Scheduled tasks** |

## Alerts and mail

| Symptom | Fix |
| --- | --- |
| No alert e-mails | **System > Mail**, **Send test email**; then **System > Alerts**, **Send test**. The worker log says why a channel was not sent |
| No messages in Slack, Teams or another channel | **Send test** on that channel's card; a webhook URL may have been revoked. See [Alerts and mail](Docs-Administration-Alerts-And-Mail) |
