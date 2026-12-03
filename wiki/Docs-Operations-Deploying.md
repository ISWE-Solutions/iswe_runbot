<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Deploying updates

Updates come from branch **`odoo`** of `ISWE-Solutions/iswe_runbot` on GitHub.
Developers push there; a server admin runs `scripts/update.sh` on the VM. The
server never runs `git`: the script downloads the commit as a tarball from
GitHub's API.

## The short version

1. Commit and push branch `odoo`. Check that the commit you want is on GitHub.
2. Check that no build is running (the **Board** or **System > Build queue**),
   or be ready to wait.
3. On the VM:

    ```bash
    sudo -v
    sudo nohup /opt/previewer/scripts/update.sh > /dev/null 2>&1 &
    tail -f /opt/previewer/update.log
    ```

4. Wait for `Updated <old> -> <new>. Roll back with: …`. Note the rollback
   command it prints.
5. Open `https://previewer.iswe.co.zm/health` and the **System** page, and
   check that the worker is responding.

`sudo -v` asks for your password in the foreground first. Without it, a
backgrounded `sudo` that needs a password stops and waits for input that never
comes. The script writes all its output to `update.log` by itself, so the
redirect to `/dev/null` loses nothing; it also stops `nohup` from creating a
`nohup.out`.

> [!WARNING]
> **Use `nohup` for every update**
>
> pve01 sometimes stalls for minutes and drops SSH sessions. An update run
> in the foreground of a dropped session can be killed between replacing
> the code and restarting the stack. Under `nohup` it carries on; reconnect
> and `tail` the log again.

## What `update.sh` does

```text
update.sh [ref] [--force]
  │
  ├─ not root? ─► re-runs itself with sudo -E
  ├─ cd to /opt/previewer; no .env? ─► stop ("run scripts/install.sh first")
  ├─ load .env; send all output to the screen and to update.log
  ├─ ask GitHub for the SHA of <ref> (default: odoo)
  ├─ same as REVISION and no --force? ─► "Already up to date." ─► exit 0
  ├─ any build with status 'building' and no --force? ─► stop, exit 1
  ├─ download the tarball of that SHA into a temporary folder
  ├─ rsync it over /opt/previewer --delete, keeping .env, REVISION, *.log, data
  ├─ delete docker-compose.override.yml
  ├─ docker compose -f docker-compose.yml build
  ├─ docker compose -f docker-compose.yml up -d     (the app migrates the database on start)
  ├─ wait up to 3 minutes for the app's health check
  │     not healthy ─► print the logs command and "Roll back with: …" ─► exit 1 (REVISION unchanged)
  ├─ write the SHA to REVISION
  ├─ prune untagged images and build cache unused for 7 days
  └─ "Updated <old> -> <new>. Roll back with: update.sh <old SHA>"
```

Step by step:

| Step | Detail |
| --- | --- |
| Root | If you are not root, the script re-runs itself with `sudo -E`. |
| Location | It works in the folder above `scripts/`, so it is `/opt/previewer` wherever you start it from. It stops if there is no `.env`. |
| Log | Everything it prints is also appended to `/opt/previewer/update.log`, starting with `=== <date time> update to ISWE-Solutions/iswe_runbot@<ref>`. |
| Target | It reads the SHA of the ref from `api.github.com`. A branch, a tag, a full or short SHA all work. It prints `Running: <REVISION>   Target: <short SHA> (<commit title>)`. |
| Up to date | Compares the first 7 characters of `REVISION` and the target. Equal, and no `--force`: `Already up to date.` and nothing else happens. |
| Builds running | Counts builds whose status is `building` in the app database. Restarting the worker fails a build in progress ("Worker restarted during the build"), so without `--force` it stops with `<n> build(s) running; restarting the worker would fail them. Wait, or rerun with --force.` Builds still **queued** do not count: they simply wait for the new worker. If Postgres cannot be asked (for example it is down), the script counts zero and carries on. |
| Download | `GET /repos/ISWE-Solutions/iswe_runbot/tarball/<SHA>`, unpacked into a temporary folder that is removed when the script ends. |
| Copy | `rsync -a --delete` from the unpacked commit to `/opt/previewer`, excluding `.env`, `REVISION`, `*.log` in the top folder and `data/`. `DATA_DIR` is also excluded if it is inside `/opt/previewer` (in production it is `/srv/previewer`, outside). Every other file in `/opt/previewer` that is not in the commit is **deleted**. |
| Override | Deletes `docker-compose.override.yml`, which the commit always contains. |
| Build | `docker compose -f docker-compose.yml build`: builds `previewer-app:latest` (Tailwind CSS, Python packages, the code). With `TLS_ENABLED=true` it would add `-f docker-compose.prod.yml`; production has `false`. |
| Restart | `up -d` recreates `app` and `worker` on the new image. Traefik, Postgres and the socket proxy are only recreated if their configuration changed. Running previews are not touched. |
| Migrations | The app runs `alembic upgrade head` and `python -m previewer.cli seed` each time it starts, before it answers. |
| Health | Polls the app container's health status every 2 seconds, 90 times (3 minutes). The app's own health check calls `/health` inside the container. Then prints each service and its status. |
| Success | Writes the full SHA to `REVISION`, prunes Docker (below), prints `Updated <old> -> <new>. Roll back with: /opt/previewer/scripts/update.sh <old SHA>` and exits 0. |
| Failure | Prints `The app is not healthy (<state>). Logs: docker compose -f docker-compose.yml logs app --tail 100` and `Roll back with: … <old SHA>`, exits 1 and leaves `REVISION` as it was. |

After a healthy update the script frees the space each rebuild leaves behind:
`docker image prune -f` (untagged images only, never one a container uses)
and `docker builder prune -f --filter until=168h` (build cache unused for 7
days). Tagged images, such as the official `odoo:<version>` images, and
volumes are never touched.

### Options

| Command | Effect |
| --- | --- |
| `update.sh` | Latest commit of `odoo` |
| `update.sh <ref>` | Another branch, a tag or a commit. Also how you roll back |
| `update.sh --force` | Runs even when already up to date, and even while builds are running (they fail) |
| `update.sh <ref> --force` | Both; the order of the arguments does not matter |
| `update.sh --help` | Prints the usage lines from the top of the script |

`--force` with the same commit is how you rebuild the image and recreate the
containers without changing the code, for example after a change to `.env`
that you want applied the same way an update is.

### A private repository

The script reads `GITHUB_TOKEN` from the environment or from `.env`. If it is
set, every call to GitHub sends it. Without it, a private repository answers
with an error and the script stops with `Cannot read <ref> from GitHub (no
such branch/commit, or a private repo: set GITHUB_TOKEN)`. The same message
appears for a misspelt ref. The token needs read access to
`ISWE-Solutions/iswe_runbot`.

`GITHUB_TOKEN` in `.env` has a second use: on the very first start, when no
Git credential exists yet, the app turns it into the **Default** Git
credential. After that the credentials live in the database (**Git
credentials** page), and changing `GITHUB_TOKEN` in `.env` only affects
`update.sh`.

## Checking what is running

```bash
cat /opt/previewer/REVISION
```

`REVISION` holds the full SHA of the last update that **became healthy**.
Compare it with the head of `odoo` on GitHub, or with the commit you meant to
deploy. To see the history of updates, with each target and result:

```bash
grep -E '^===|^Running|^Updated|not healthy|build\(s\) running' /opt/previewer/update.log | tail -20
```

`REVISION` and the files in `/opt/previewer` can disagree when an update
stopped half-way: the code was copied but the build failed, or the app never
became healthy. The files then belong to the new commit and `REVISION` still
names the old one. Run the update again, or roll back, to bring them back in
line.

The dashboard does not show the deployed commit; `REVISION` is the only
record on the server.

## Rolling back

Run the script with the previous commit. The end of every successful run, and
every failed health check, prints the exact command:

```bash
sudo -v
sudo nohup /opt/previewer/scripts/update.sh <previous SHA> > /dev/null 2>&1 &
tail -f /opt/previewer/update.log
```

The previous SHA is also in `update.log`, on the `Running:` line of the
update you are undoing.

### Rolling back across a database migration

The app migrates the database forward when it starts, and the migrations are
not undone by a rollback. If the update you are undoing added a migration (a
new file under `migrations/versions/`), the older code does not know the
database's revision. Its `alembic upgrade head` then stops with an error like
`Can't locate revision identified by '<id>'`, and the app restarts over and
over without becoming healthy.

Check before you roll back. On a machine with the repository:

```bash
git diff --stat <previous SHA> <current SHA> -- migrations/versions/
```

If that lists files, choose one of these:

1. **Downgrade first, then roll back** (keeps everything since the update).
   While the newer code still runs, step the database back to the older
   code's revision, then run the rollback:

    ```bash
    cd /opt/previewer
    sudo docker compose -f docker-compose.yml exec app alembic history | head
    sudo docker compose -f docker-compose.yml exec app alembic downgrade <older revision id>
    ```

    `<older revision id>` is the newest migration that the older commit
    already had. Every migration in the repository has a `downgrade()`, but a
    downgrade that drops a column loses what was in it.

2. **Restore the backup taken before the update** (loses changes made since).
   See [Backup and restore](Docs-Operations-Backup-And-Restore).

Ask the developers if you are not sure which revision belongs to which
commit. Rolling back soon after a bad update keeps either option small.

## First install

`scripts/install.sh` is a one-time set-up for Ubuntu 24.04. It is how the
stack is created; after that, every change goes through `update.sh`. The
script assumes the code is already in place and `.env` is filled in.

1. Install Docker Engine and the Compose v2 plugin. The script checks both
   and stops with a link to Docker's install page if either is missing.
2. Put the code in `/opt/previewer`. The script runs from "the repo root"
   and does not fetch code itself. To match how `update.sh` works later,
   unpack a GitHub tarball of the commit (needs `GITHUB_TOKEN` if the
   repository is private):

    ```bash
    sudo mkdir -p /opt/previewer
    curl -fsSL -H "Authorization: Bearer <read token>" \
      https://api.github.com/repos/ISWE-Solutions/iswe_runbot/tarball/odoo \
      | sudo tar -xz -C /opt/previewer --strip-components=1
    sudo rm -f /opt/previewer/docker-compose.override.yml
    ```

3. Create `.env` from `.env.example` and fill it in. `install.sh` stops
   unless `DATA_DIR`, `ENCRYPTION_KEY`, `SECRET_KEY`, `POSTGRES_PASSWORD` and
   `ADMIN_EMAIL` are set. For the pve01 proxy set-up also set
   `DOMAIN=previewer.iswe.co.zm`, `TLS_ENABLED=false`, `PUBLIC_HTTPS=true`
   and `TRUSTED_PROXY_IPS` (see [The production server](Docs-Operations-Production#settings-in-env-that-production-depends-on)).
   The two key-generating commands are in `.env.example`.
4. Run the script as a sudo-capable user:

    ```bash
    cd /opt/previewer
    scripts/install.sh
    ```

    It creates `DATA_DIR` with `repos/`, `builds/`, `filestore/`,
    `logs/traefik/`, `checkouts/` and `letsencrypt/`, and hands it to your
    user. It then builds and starts the stack, waits up to 2 minutes for
    `previewer-app-1` to be healthy, and runs
    `python -m previewer.cli create-user` for the `ADMIN_EMAIL` address,
    which prompts for a password (at least 8 characters). It ends with
    `Done. Open http://<DOMAIN>`: with `TLS_ENABLED=false` it prints
    `http`, but behind the proxy the address to open is `https://`.

5. `install.sh` does not write `REVISION`. Run `update.sh` once afterwards,
   so the server records which commit it runs: the first run sees `Running:
   none`, updates to the head of `odoo` and writes `REVISION`.
6. Set up the proxy site and certificate on pve01:
   [Proxy and wildcard certificate](Docs-Operations-Proxy-And-Certificate).

The next steps after the first sign-in (Git credentials, Odoo versions,
projects) are in [Getting started by job](Docs-Getting-Started).

> [!NOTE]
> **Not verified on the VM**
>
> How `/opt/previewer` was first populated on VM 132 is not recorded in the
> repository. Step 2 is the method that matches `update.sh`; a `git clone`
> followed by deleting `.git` and the override would work the same.
