<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Backup and restore

The Previewer backs up its own database every day, on the same disk. It has
no tooling to copy backups off the server and no restore command. This page
says what the built-in backup covers, then gives manual procedures for an
off-server copy and for a restore. Those procedures are **recommendations**
built from the code and Compose file; they have not been rehearsed on the VM.

## What needs backing up

| What | Where | Back up? |
| --- | --- | --- |
| **App database** `previewer` | Postgres, volume `previewer_pgdata` | **Yes.** Everything you set up: projects, branches, module sets, dependencies, Git credentials, Odoo versions, users, settings, alert channels, mail settings, and the history of builds and jobs |
| **`.env`** | `/opt/previewer/.env` | **Yes, separately and securely.** Git tokens, webhook secrets, client secrets and the SMTP password are stored encrypted with `ENCRYPTION_KEY`: a database backup without the matching `.env` cannot decrypt them |
| Daily dumps | `/srv/previewer/backups/` | **Yes, off the server.** They are on the same disk as everything else |
| Build logs | `/srv/previewer/logs/` | Optional. Useful history, not needed to run |
| Preview databases | Postgres, one per build | No. Disposable: any preview can be rebuilt from its branch |
| Git mirrors, build exports, filestores, Enterprise checkouts, base databases | `/srv/previewer/repos`, `builds`, `filestore`, `checkouts`, `templates` | No. Fetched or made again by the next build |
| Code | `/opt/previewer` | No. On GitHub; `REVISION` says which commit |

## The built-in daily backup

The worker's scheduled task `backup` runs once a day:

- It runs `pg_dump -U <POSTGRES_USER> --no-owner <POSTGRES_DB>` inside the
  `postgres` container and gzips the output to
  `/srv/previewer/backups/previewer-YYYY-MM-DD.sql.gz` (the date in UTC). It
  writes to a `.tmp` file first and renames it only if `pg_dump` succeeded.
- It then deletes `previewer-*.sql.gz` files older than **Keep app database
  backups for (days)** on **System > Settings** (14 by default).
- Its result shows on **System > Scheduled tasks**, for example
  `previewer-2026-12-02.sql.gz (412 kB), removed 1 old backup(s)`, or the
  error (`pg_dump exited <code>: …`, or `postgres container not found on the
  previewer network`).

It dumps the **app database only**. Preview databases are never backed up.

Check that it is working:

```bash
ls -lh /srv/previewer/backups/
```

There should be one file per day for the last 14 days, the newest from today
or yesterday.

## Taking a backup by hand

Before a risky update, a migration or a restore, take a dump yourself:

```bash
cd /opt/previewer
sudo sh -c 'docker compose -f docker-compose.yml exec -T postgres pg_dump -U previewer --no-owner previewer | gzip > /srv/previewer/backups/manual-$(date +%F-%H%M).sql.gz'
ls -lh /srv/previewer/backups/
```

`previewer` is the default database name and user; use the values of
`POSTGRES_DB` and `POSTGRES_USER` in `.env` if they differ. The whole pipeline
runs inside `sudo sh -c` so the file can be written whoever owns the folder.

The daily clean-up only deletes files named `previewer-*.sql.gz`, so
`manual-*` dumps stay until you delete them. Do not keep dumps in
`/opt/previewer`: the next update deletes them.

## Copying backups off the server (recommended)

Nothing in the Previewer copies backups anywhere else, so losing the VM or
its disk loses every backup. Recommended:

1. **Once, and after every change to `.env`:** give the server admins a copy
   of `/opt/previewer/.env` to keep in the team's secret store. Never put it
   in a chat, a ticket or a Git repository.
2. **Daily:** copy `/srv/previewer/backups/` to a machine that is not on
   pve01. Pulling from the other machine is safer than pushing from the VM,
   because the VM then holds no credentials for the backup store. For
   example, from a backup host whose user can SSH to the VM and read the
   folder:

    ```bash
    rsync -a <vm ssh alias>:/srv/previewer/backups/ /backups/previewer/
    ```

    Run it from cron after the worker's daily dump. The dumps are small
    (hundreds of kilobytes to a few megabytes).

3. **Optionally,** copy `/srv/previewer/logs/` the same way to keep build
   history. Copying the whole of `/srv/previewer` is possible but mostly
   wasted: it is dominated by Git mirrors, build exports and filestores that
   the Previewer makes again.

## Restoring the app database on the same server

Use this when the configuration was damaged or deleted, and the stack is
otherwise fine.

1. **Pick the dump.** The newest good `previewer-*.sql.gz` or `manual-*`
   file in `/srv/previewer/backups/` (or one copied back from off the
   server).

2. **Make sure the code is not older than the dump.** The app migrates the
   database forward when it starts, but cannot work with a database from a
   newer version of the code (see
   [Rolling back across a database migration](Docs-Operations-Deploying#rolling-back-across-a-database-migration)).
   Restoring an older dump into the current code is fine: the app brings it
   up to date.

3. **Take a dump of the current state**, in case you need to go back
   ([Taking a backup by hand](#taking-a-backup-by-hand)).

4. **Stop the app and the worker**, so nothing writes while you restore:

    ```bash
    cd /opt/previewer
    sudo docker compose -f docker-compose.yml stop app worker
    ```

    Traefik, Postgres and the preview containers stay up, but previews do
    not open while the app is stopped: Traefik asks the app about every
    preview request (forward-auth), even for projects that need no login.
    Keep the gap short.

5. **Recreate the empty database and load the dump:**

    ```bash
    sudo docker compose -f docker-compose.yml exec -T postgres psql -U previewer -d postgres -c 'DROP DATABASE previewer WITH (FORCE)'
    sudo docker compose -f docker-compose.yml exec -T postgres psql -U previewer -d postgres -c 'CREATE DATABASE previewer'
    gunzip -c /srv/previewer/backups/<file>.sql.gz | sudo docker compose -f docker-compose.yml exec -T postgres psql -U previewer -d previewer -v ON_ERROR_STOP=1 -q
    ```

    Connect to the `postgres` database for the `DROP` and `CREATE`: you
    cannot drop the database you are connected to. Only the app database is
    dropped; the preview databases are separate and untouched.

6. **Start the app and the worker again:**

    ```bash
    sudo docker compose -f docker-compose.yml up -d
    ```

    The app runs any migrations the dump needs. When the worker starts it
    marks jobs and builds that were in progress in the dump as failed
    ("worker restarted"), cleans those builds up, and re-applies the database
    isolation rules.

7. **Check** `/health`, the **System** page and the **Board**. Previews
   created or deleted after the dump was taken no longer match what the
   database says: rebuild a branch whose preview does not open, and delete
   leftovers you do not want.

## Rebuilding the server from backups

Use this when the VM is lost. You need the `.env` copy, a recent dump and,
ideally, the commit that was running (`REVISION`, or the last `Updated`
line of a copied `update.log`).

1. **Make a new Ubuntu VM** with Docker Engine and the Compose v2 plugin, and
   apply the [host tuning](Docs-Operations-Health-Logs-Housekeeping#host-tuning).

2. **Put the code in `/opt/previewer`** at the commit that was running, as in
   [First install](Docs-Operations-Deploying#first-install) step 2 (use the SHA instead
   of `odoo` in the URL), and delete `docker-compose.override.yml`.

3. **Restore `.env`** to `/opt/previewer/.env`. Keep `ENCRYPTION_KEY` and
   `SECRET_KEY` exactly as they were. If the proxy will reach the new VM from
   a different address, nothing in `.env` changes; if the proxy itself moved,
   update `TRUSTED_PROXY_IPS`.

4. **Create the data folders** and put the dumps back:

    ```bash
    sudo mkdir -p /srv/previewer/{repos,builds,filestore,logs/traefik,checkouts,backups}
    sudo cp <copied dumps> /srv/previewer/backups/
    ```

5. **Start Postgres only.** On a new volume the image creates the empty
   `previewer` database and its user from `.env`:

    ```bash
    cd /opt/previewer
    sudo docker compose -f docker-compose.yml up -d postgres
    sudo docker compose -f docker-compose.yml ps postgres
    ```

    Wait until it shows `healthy`.

6. **Load the dump** before the app first starts, so the app finds the
   restored tables instead of creating new empty ones:

    ```bash
    gunzip -c /srv/previewer/backups/<file>.sql.gz | sudo docker compose -f docker-compose.yml exec -T postgres psql -U previewer -d previewer -v ON_ERROR_STOP=1 -q
    ```

7. **Build and start the rest:**

    ```bash
    sudo docker compose -f docker-compose.yml build
    sudo docker compose -f docker-compose.yml up -d
    ```

    Do not run `install.sh` here: it would start the app on an empty
    database first. Users and their passwords are in the restored database,
    so no new admin is needed.

8. **Record the commit:** write the SHA to `/opt/previewer/REVISION`, or run
   `update.sh --force` once (which also writes it).

9. **Point the proxy at the new VM** if its address changed: `proxy_pass` in
   the nginx sites on CT 100, then `nginx -t` and a reload (see
   [Proxy and wildcard certificate](Docs-Operations-Proxy-And-Certificate)).

10. **Pull the Odoo images and rebuild the previews.** The restored database
    lists builds whose databases, Postgres roles, folders and containers do
    not exist on the new VM. Pull the images from **Odoo versions > Pull
    image**, then rebuild the branches the team needs and delete the rest.

> [!NOTE]
> **Not rehearsed**
>
> The restore procedures follow from the Compose file, the backup task and
> the worker's start-up code. Neither has been run against the production
> VM. Starting or waking a restored build whose container no longer
> exists fails with `Container pv-<id> no longer exists; rebuild the
> branch`; what the rest of the worker does with such builds (for example
> the scheduled clean-ups) was not traced. Expect to rebuild those
> branches by hand, and rehearse a restore on a test VM before you need
> it.
