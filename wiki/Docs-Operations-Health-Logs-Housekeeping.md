<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Health, logs and housekeeping

How to tell whether the Previewer is healthy, where each log is, what keeps
the disk from filling up, and how the VM itself is tuned. Run the
`docker compose` commands on this page from `/opt/previewer`.

## Health checks

### `/health`

`https://previewer.iswe.co.zm/health` answers without signing in. Use it for
uptime monitoring. On the VM itself, past the proxy:

```bash
curl -s -H 'Host: previewer.iswe.co.zm' http://localhost/health
```

It returns JSON like this:

```json
{
  "db": {"ok": true},
  "queue": {"done": 1843, "failed": 12, "queued": 1, "running": 2},
  "worker": {"ok": true, "age_seconds": 4.2, "docker_ok": true, "running_jobs": 2},
  "ok": true
}
```

| Field | Meaning |
| --- | --- |
| `db.ok` | The app can run `SELECT 1` on its database. When false, `db.error` names the exception class |
| `queue` | Number of jobs in the `jobs` table per status |
| `worker.ok` | The worker's heartbeat file (`/srv/previewer/worker.heartbeat`) is at most **60 seconds** old. `"reason": "no heartbeat"` when the file is missing or unreadable |
| `worker.docker_ok` | The worker could reach Docker at its last heartbeat |
| `worker.running_jobs` | Jobs the worker is running now |
| `ok` | The same as `db.ok` |

The HTTP status follows the database only: **200** when it is reachable,
**503** when not. A 200 with `"worker": {"ok": false}` means the dashboard
works but nothing is being built, started or cleaned up. Monitor the body,
not just the status code.

### Container health

```bash
sudo docker compose -f docker-compose.yml ps
```

| Service | Health check | Healthy when |
| --- | --- | --- |
| `postgres` | `pg_isready` every 5 seconds, 20 tries | It accepts connections |
| `app` | Python calls `http://localhost:8000/health` every 10 seconds, 30 tries | `/health` answers 200, so the database is reachable |
| `traefik`, `socket-proxy`, `worker` | none | They show `Up`. The worker's health is its heartbeat, above |
| `ollama` | none | It shows `Up`. **System → AI assistant** says whether the app can reach it (**Reachable**) and whether the model is downloaded. `/health` does not include it |

Preview containers have their own check: Traefik only routes to a `pv-*`
container that Docker reports healthy.

### The System page

**System** in the dashboard shows the same facts and more:

- **Worker** card: heartbeat age and whether Docker is reachable, or **Not
  responding** with the last heartbeat age.
- **Disk** card: used and free space of the disk holding `/srv/previewer`, a
  red bar and a banner (`Disk <n>% full`) past **Warn when the disk is this
  full (%)** (80 by default), and a **Docker** line with images (and how much
  of that no container uses), build cache and volumes.
- **Scheduled tasks** tab: the last run and result of each task, including
  `backup`.
- **Previews** tab and **Server** card: memory and CPU per preview and for the
  host.

See [The System page and its settings](Docs-Administration-System).

## Where the logs are

| What | Where | Kept |
| --- | --- | --- |
| Dashboard (requests, sign-in, errors) | `sudo docker compose -f docker-compose.yml logs -f app` | Docker: 3 × 10 MB |
| Worker (builds, scheduled tasks, alerts, mail) | `sudo docker compose -f docker-compose.yml logs -f worker` | Docker: 3 × 10 MB |
| Traefik (routing errors) | `sudo docker compose -f docker-compose.yml logs -f traefik` | Docker: 3 × 10 MB |
| Postgres | `sudo docker compose -f docker-compose.yml logs -f postgres` | Docker: 3 × 10 MB |
| The AI model server | `sudo docker compose -f docker-compose.yml logs -f ollama` | Docker: 3 × 10 MB |
| A preview's Odoo output | `sudo docker logs pv-<build id>` (also followed into the build log) | Docker: 3 × 10 MB |
| One build's log (also on its build page) | `/srv/previewer/logs/<build id>.log` | Until the build is removed; failed builds' logs after **Keep failed build logs for (days)** |
| Preview visits (JSON access log) | `/srv/previewer/logs/traefik/access.log` | Emptied once past 50 MB, right after it is read |
| Updates | `/opt/previewer/update.log` | Forever: appended to on every run, never rotated |
| nginx on the proxy | CT 100: `/var/log/nginx/previewer-wildcard.*.log` | nginx's own rotation |
| Wildcard renewal | CT 100: `/root/previewer-wildcard-certbot.log` | Overwritten on each renewal |
| The VM's system journal | `journalctl` | Capped at 500 MB |

Add `--tail 200` to a `logs` command to see only the last lines, and
`--since 1h` to limit it by time.

## Disk and Docker housekeeping

Docker keeps everything until something removes it. The Previewer and the
server clean up after themselves as follows.

| What would grow | What keeps it in check |
| --- | --- |
| Builds that were replaced, failed builds, deleted and stale branches | Worker tasks `cleanup_builds` (hourly), `cleanup_deleted` (hourly), `cleanup_stale` (daily). Rules and settings: [Scheduled work, sleep and cleanup](Docs-How-It-Works-Scheduled-Work) |
| Finished jobs (the poll alone adds hundreds a day) | `cleanup_jobs`, daily: deletes finished jobs older than 30 days |
| Enterprise checkouts and leftover build folders | `prune_enterprise`, daily |
| Ready-made base databases | `prune_db_templates`, every 6 hours |
| Images the Previewer builds (`previewer-odoo:*`) | `prune_images`, every **Prune unused build images every (days)** (7 by default): removes those no container uses, plus untagged images carrying the Previewer's labels. Other images on the host are never touched |
| The old `previewer-app` image each update leaves untagged, and build cache | `update.sh`, after a healthy update: `docker image prune -f` and `docker builder prune -f --filter until=168h` |
| App database backups | `backup` deletes its own dumps older than **Keep app database backups for (days)** (14 by default). Hand-made dumps with other names are never deleted |
| Docker output of every container | json-file, 10 MB × 3 per container: on the six services (Compose), on each preview (the worker) and as the host default (`/etc/docker/daemon.json`) |
| Traefik's access log | The `visits` task empties it once it passes 50 MB, right after reading it |
| The system journal | Capped at 500 MB |
| `update.log` | Nothing. It is small, but empty it by hand if it ever matters |
| AI models in `/srv/previewer/ollama/` | Nothing. The default model is about 1 GB; each other model you download adds its own size, and the Previewer has no button to delete one. Ollama's own command removes one: `sudo docker compose -f docker-compose.yml exec ollama ollama rm <model>` |
| Saved AI answers in `/srv/previewer/ai/` | Nothing: they stay when their build is deleted. Each is a small JSON file |
| The `ollama/ollama` image | Not touched by `prune_images` (it only removes images the Previewer built) nor by `docker image prune -f` while it is tagged and in use |

**Tagged Odoo images are kept on purpose.** Neither `update.sh` nor
`prune_images` removes the official `odoo:18`, `odoo:19` and `odoo:20` images,
even when no preview is using one at the moment: pulling them again would slow
the next build of that version by several minutes. Do not run
`docker image prune -a` or `docker system prune -a` on the server; they would
remove these images (and every image not in use at that moment).

### When the disk fills up anyway

The worker protects itself in two places:

- **Before claiming a build**, each build thread checks free space and waits
  while it is below **Pause new builds below this much free disk (GB)** (5 by
  default).
- **Every 30 seconds**, the `disk_guard` task holds queued builds for 5
  minutes at a time while free space is low. Each held build's log gets
  `Waiting for disk space: <n> GB free, need <m> GB`, and the task reports
  `low disk: <n> GB free (need <m>); held <k> build(s)`.

Builds wait instead of failing half-way, but they do not resume until space
is freed. To free space:

1. See where it went:

    ```bash
    df -h / /srv/previewer
    sudo docker system df
    sudo du -sh /srv/previewer/* | sort -h
    ```

2. Delete previews nobody needs and old failed builds in the dashboard; their
   databases, filestores and folders go with them.
3. Check **System > Scheduled tasks** for a pruning task whose last result
   is an error. There is no button to run a task early; the tasks run on
   their own schedule.
4. Remove Docker build cache by hand if `docker system df` shows a lot of it:

    ```bash
    sudo docker builder prune -f
    ```

5. If `/var/lib/docker/volumes` is the large part, it is Postgres: preview
   databases. Deleting previews in the dashboard drops their databases.

## Host tuning

These settings were made on VM 132 on 2 December 2026. They are not in the
repository, so a rebuilt VM needs them again.

| Setting | File | Value | Why |
| --- | --- | --- | --- |
| Journal size | `/etc/systemd/journald.conf.d/size.conf` | `SystemMaxUse=500M` | Keeps the journal from filling the disk |
| Swap | `/swapfile`, listed in `/etc/fstab` | 2 GB | A memory spike slows the server down instead of the kernel killing a container (Postgres included) |
| Swappiness | sysctl | `vm.swappiness=10` | Swap is used only under real memory pressure |
| Docker log default | `/etc/docker/daemon.json` | `"log-driver": "json-file"`, `"log-opts": {"max-size": "10m", "max-file": "3"}` | Same cap as the Compose file, for any container that does not set its own |
| Live restore | `/etc/docker/daemon.json` | `"live-restore": true` | Restarting the Docker daemon (for example on a Docker upgrade) does not stop the running containers |

To check them:

```bash
cat /etc/systemd/journald.conf.d/size.conf
journalctl --disk-usage
swapon --show
sysctl vm.swappiness
cat /etc/docker/daemon.json
sudo docker info --format '{{.LoggingDriver}} live-restore={{.LiveRestoreEnabled}}'
```

To set them on a new VM (as root):

```bash
mkdir -p /etc/systemd/journald.conf.d
printf '[Journal]\nSystemMaxUse=500M\n' > /etc/systemd/journald.conf.d/size.conf
systemctl restart systemd-journald

fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
echo 'vm.swappiness=10' > /etc/sysctl.d/99-swappiness.conf && sysctl --system

cat > /etc/docker/daemon.json <<'EOF'
{
  "log-driver": "json-file",
  "log-opts": {"max-size": "10m", "max-file": "3"},
  "live-restore": true
}
EOF
systemctl restart docker
```

> [!NOTE]
>
> The file names and values above come from the record of the 2 December
> 2026 tuning. The exact contents of the files on the VM, and the name of
> the sysctl file that sets `vm.swappiness`, were not checked from here.
> The Docker log default applies only to containers created after the
> change.

Memory limits for previews and builds are set in the dashboard, not on the
host. The Previewer caps the number of running previews to what fits in
Docker's memory: previews × memory per preview + builds × memory per build +
`RESERVED_MEMORY` (2 GB by default), times **Memory overcommit**. See
[Isolation, memory and naming](Docs-How-It-Works-Isolation-And-Capacity).
