<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Running it locally

This page sets up the whole Previewer on your own machine with Docker: the
dashboard, the worker, Postgres, Traefik and real Odoo previews. It then walks
through the first sign-in and a first project, and lists the problems people
usually hit.

Locally, the stack works like production with three differences:

| | Local | Production |
| --- | --- | --- |
| Address | `http://preview.localhost`, previews at `http://<project>-<branch>.preview.localhost` | `https://previewer.iswe.co.zm`, previews at `https://<project>-<branch>.previewer.iswe.co.zm` |
| Compose files | `docker-compose.yml` **plus** `docker-compose.override.yml`, loaded automatically | `docker-compose.yml` only (`-f docker-compose.yml`), never the override |
| Pushes | GitHub cannot reach `*.localhost`, so the **poll** task picks up new commits (every 5 minutes) | GitHub webhooks, with the poll as a fallback |

Browsers and `curl` resolve every `*.localhost` name to your own machine, so
no DNS setup is needed. Traefik on port 80 sends `preview.localhost` to the
dashboard and each preview host to its container, as described in
[Architecture](Docs-How-It-Works-Architecture).

## What you need

- **Docker** with Compose v2: Docker Desktop on macOS or Windows, or Docker
  Engine with the Compose plugin on Linux.
- **Port 80 free.** Traefik publishes it on your machine.
- **Disk space.** Each Odoo image is large, the first Enterprise fetch of a
  version is the biggest download of all, and builds are held while less than
  5 GB is free (see [Builds stay queued](#builds-stay-queued-waiting-for-disk-space)).
- **Memory.** A preview may use up to 1.5 GB and a build up to 2 GB, plus
  2 GB kept for the stack. On Docker Desktop this comes out of the memory you
  give its VM.
- **A GitHub token** with read access (Contents and Metadata) to the
  repositories you want to preview. See
  [Git credentials](Docs-Administration-Git-Credentials).
- **Node.js and npm**, only if you will run the [browser tests](Docs-Development-Testing#the-playwright-suite).

## 1. Get the code

```bash
git clone https://github.com/ISWE-Solutions/iswe_runbot.git
cd iswe_runbot
git checkout odoo
```

All the Previewer code is on branch `odoo`. The default branch of the
repository holds the older app it replaced.

## 2. Create `.env`

Compose reads `.env` in the repository folder, both for the containers
(`env_file: .env`) and to fill in `${...}` values in the Compose files. Create
it **once** from the template:

```bash
cp .env.example .env
```

> [!WARNING]
> **Copy the template only once**
>
> Never copy `.env.example` over an existing `.env`. It blanks
> `SECRET_KEY` and `ENCRYPTION_KEY`, and a new `ENCRYPTION_KEY` makes every
> saved Git token, webhook secret and client secret unreadable.

Then set these values in `.env`:

| Variable | Local value | Why |
| --- | --- | --- |
| `DOMAIN` | `preview.localhost` | The template has an example domain; locally it must be `preview.localhost` |
| `DATA_DIR` | An absolute path inside your home folder, for example the `data` folder of your checkout | On macOS, `/srv` cannot be created and is not shared with Docker Desktop. A path with spaces is fine. `data` is ignored by Git and by the image build |
| `SECRET_KEY` | 32 or more random characters | The app and the worker refuse to start without it |
| `ENCRYPTION_KEY` | A Fernet key | Encrypts Git tokens and other secrets in the database |
| `POSTGRES_PASSWORD` | Any value you choose | Compose refuses to start without it |
| `GITHUB_USERNAME`, `GITHUB_TOKEN` | Optional | On first start they become the **Default** Git credential, so you can skip adding one by hand |
| `TLS_ENABLED`, `PUBLIC_HTTPS` | `false` (as in the template) | Local previews are plain HTTP |

Generate the two keys with the commands from the template:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"                          # SECRET_KEY
python3 -c "import base64,os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"  # ENCRYPTION_KEY
```

Leave everything else as it is. Every variable is described in
[Environment variables](Docs-Reference-Environment).

## 3. Start the stack

```bash
docker compose up -d --build
```

The first run builds the `previewer-app` image (Python packages plus the
Tailwind CSS) and pulls Traefik, the socket proxy and Postgres. Then:

1. `postgres` starts and becomes healthy.
2. `app` runs `scripts/start-app.sh`: `alembic upgrade head`, then
   `python -m previewer.cli seed` (the Odoo versions 18.0, 19.0 and 20.0, and
   the Default credential from `GITHUB_TOKEN`), then Uvicorn on port 8000.
3. `worker` starts once `app` is healthy.

Check it:

```bash
docker compose ps                       # five services, app and postgres "healthy"
curl -s http://preview.localhost/health  # {"db": {"ok": true}, ..., "worker": {"ok": true, ...}, "ok": true}
```

### What the override changes

`docker-compose.override.yml` is loaded because it sits next to
`docker-compose.yml`. It makes the stack convenient for development:

| Service | Change | Effect |
| --- | --- | --- |
| `app` | Mounts `previewer/`, `migrations/`, `tests/`, `wiki/`, `pytest.ini` and `alembic.ini` from your checkout | Code, templates, migrations and tests change without a rebuild |
| `app` | `UVICORN_EXTRA=--reload --reload-dir /app/previewer` | Uvicorn restarts when a file under `previewer/` changes |
| `worker` | Mounts `previewer/` | The worker sees your code, but only after `docker compose restart worker`: it has no auto-reload |
| `ollama` | `profiles: ["ai"]` | The AI assistant's model server (a large image, about 3.4 GB) does not start with a plain `docker compose up -d` |

To try the AI assistant locally, start the model server too, then switch
it on and download the model under **System > AI assistant**
([AI assistant](Docs-Administration-System#ai-assistant)):

```bash
docker compose --profile ai up -d
```

Without it, the **AI assistant** tab shows **Ollama** as **Not reachable**.

Two things still need `docker compose up -d --build`: a change to
`requirements.txt`, and new Tailwind classes. The CSS is built into the image
at `/app/build/app.css`, outside the mounted folder, so a class that no
template used before has no style until the image is rebuilt.

## 4. Sign in for the first time

Create your user with the command line (it asks for a password of at least
8 characters):

```bash
docker compose exec app python -m previewer.cli create-user --email admin@preview.localhost --name Admin
```

Running it again for the same email resets the password and reactivates the
user. `admin@preview.localhost` is the login the [browser tests](Docs-Development-Testing#the-playwright-suite)
use by default; any email works.

Open <http://preview.localhost> and sign in with email and password. The
**Sign in with Microsoft** and **Sign in with GitHub** buttons stay greyed out
until they are set up on **System > Sign-in**
([Sign-in with Microsoft and GitHub](Docs-Administration-Sign-In)). There are
no roles: your user can do everything.

## 5. Pull the Odoo images (optional)

A build pulls its Odoo image when it is missing, but that makes the first
build slow. Pull them ahead, either in a terminal or with **Odoo versions >
Pull image** in the dashboard (which queues a `pull` job for the worker):

```bash
docker pull odoo:18 && docker pull odoo:19 && docker pull odoo:20
```

Pull only the versions you need if disk space is short.

## 6. A first project

The quickest check that the whole stack works needs no repository at all:
open **Try Odoo**, give it a name, pick 18.0 Community, tick no apps and
press **Create and build**. When the build is `running`, open the link: a
clean Odoo at `http://<name>.preview.localhost`.

Then add a real project:

1. **Git credentials**: if you did not set `GITHUB_TOKEN`, add a credential
   (a GitHub username and a read-only token). The first one becomes the
   default. Press **Test** to see who the token signs in as.
2. **Projects > Add project**: name, the repository URL, the Odoo version and
   edition. Press **Test connection**, then **Save and continue**.
3. On the project's **Dependencies** tab, add any other repositories the
   modules need, with the branch to use per Odoo version.
4. The project's branches appear after the first `sync` job (a few seconds).
   Select the branch you want, for example `v18`. The dependency check runs
   and, if it passes, a build is queued.
5. Open the build to follow its log. After a minute or two it is `running`.
6. Open the preview at `http://<project>-<branch>.preview.localhost`. A
   project that needs a dashboard login sends you through
   `/auth/preview-pass` first, which sets the preview pass cookie on
   `.preview.localhost`. Log in to Odoo with the preview login given in the
   [Overview](Docs-Overview#the-words-it-uses).

For an **Enterprise** project, set the Enterprise source on **Odoo versions**
first (or `ENTERPRISE_REPO_URL` in `.env`), and make sure the credential can
read that repository.

Every screen is explained in [Projects](Docs-Using-Projects) and
[Branches and builds](Docs-Using-Branches-And-Builds); the
[worked example](Docs-Using-Worked-Example) goes through a whole feature
branch.

After a push, either wait for the poll (every **Poll GitHub every (minutes)**,
5 by default) or press **Pull latest & rebuild** on the branch.

## Everyday commands

| Task | Command |
| --- | --- |
| Follow the worker | `docker compose logs -f worker` |
| Follow the dashboard | `docker compose logs -f app` |
| Apply worker code changes | `docker compose restart worker` |
| Apply `.env` changes | `docker compose up -d` (a restart does not re-read `env_file`) |
| Run the tests | `docker compose exec app pytest -q` ([Tests](Docs-Development-Testing)) |
| New migration after a model change | `docker compose run --rm app alembic revision --autogenerate -m "..."` |
| Open the app database | `docker compose exec postgres psql -U previewer previewer` |
| List preview containers | `docker ps --filter label=previewer.build_id` |
| Rewrite the wiki copies after editing the manual | `docker compose exec app python -m previewer.cli manual-wiki` |
| Health | `curl -s http://preview.localhost/health` |

Use the user and database names from your `.env` if you changed
`POSTGRES_USER` or `POSTGRES_DB`.

## Stopping and starting over

`docker compose down` stops the stack and keeps everything: the `pgdata`
volume and `DATA_DIR`. Preview containers (`pv-<build id>`) are created by the
worker, not by Compose, so they keep running and stay attached to the
`previewer_previews` network.

To start again from nothing (local only: this deletes every project, user
and preview):

```bash
docker rm -f $(docker ps -aq --filter label=previewer.build_id)   # preview and build containers
docker compose down -v                                             # the stack and the pgdata volume
rm -rf data                                                        # DATA_DIR, if it is ./data
```

Images the worker built (`previewer-odoo:<version>-<hash>`) are left behind;
remove them with `docker image rm` if you need the space.

## Common local problems

### Port 80 is already allocated

`docker compose up` fails with "Bind for 0.0.0.0:80 failed: port is already
allocated". Something else listens on port 80: another Traefik, nginx or a
second checkout of this stack. Stop it, then run `docker compose up -d`
again.

### `set POSTGRES_PASSWORD in .env`

Compose stops before starting anything. `.env` is missing, or
`POSTGRES_PASSWORD` in it is blank. Run Compose from the repository folder,
where `.env` is.

### The app or the worker keeps restarting

`docker compose logs app` shows `SECRET_KEY is not set` or `SECRET_KEY is
too weak`. Both processes check it at start. Set a random value of at least
32 characters (not `changeme`, `secret` and the like), then `docker compose
up -d`.

### Saving a credential fails, or "Cannot decrypt stored secret"

`ENCRYPTION_KEY is not set` means the key is blank. `Cannot decrypt stored
secret: ENCRYPTION_KEY changed?` means the database holds secrets encrypted
with an older key. Put the old key back; if it is lost, delete and re-enter
the Git credentials, webhook secrets and System settings that hold secrets,
or start over.

### Postgres refuses the password after you changed it

Postgres sets its password only when the `pgdata` volume is first created.
Changing `POSTGRES_PASSWORD` later breaks the app's login. Put the old value
back, or start over with `docker compose down -v`.

### `preview.localhost` does not open

Chrome, Firefox and `curl` resolve `*.localhost` by themselves. If your
browser or system does not, add the names to your hosts file. A hosts file
has no wildcards, so each preview host needs its own line. Also check that
`DOMAIN` in `.env` is `preview.localhost`.

### "No preview at …"

The host does not belong to any branch: a typo, or the project or branch slug
changed and the preview moved to a new address. The board links to the
current one.

### My worker change does nothing

The worker has no auto-reload. Run `docker compose restart worker`. A restart
fails any build that is running at that moment ("worker restarted").

### Builds stay queued, "Waiting for disk space"

The worker holds builds while free space in `DATA_DIR` is below **Pause new
builds below this much free disk (GB)** (5 by default). On Docker Desktop, the
images live in its own disk image, which can be full even when your Mac is
not. Free space (`docker image prune`, old `previewer-odoo` images, the
`data` folder of old builds), or lower the setting on **System > Settings**.

### Only one or two previews stay awake

The running limit is capped to what fits in Docker's memory: previews ×
**Memory per preview** + builds × **Memory per build** + 2 GB reserved. On
Docker Desktop that is the VM's memory, often small. The **Previews** card on
**System** shows the limit and why. Give Docker Desktop more memory, or lower
**Memory per preview** or **Builds at the same time**.

### The build fails while fetching

`Commit … not found in the repository (force-pushed?)`, or a GitHub error
naming the credential, means the token cannot read the repository or the
commit is gone. Press **Test** on the Git credentials page, then **Pull
latest & rebuild**. For Enterprise, check the source on **Odoo versions**.
Other failures are explained on the build's **Why it failed** tab: see
[Why a build failed](Docs-Using-Failures-And-Tests).

### `docker compose down` says a network has active endpoints

Preview containers are still attached to `previewer_previews`. Remove them
first (`docker rm -f $(docker ps -aq --filter label=previewer.build_id)`), or
leave the network; the next `up` reuses it.

### Pushes do not rebuild

Expected locally: GitHub cannot deliver webhooks to `*.localhost`. The poll
finds the new commit within **Poll GitHub every (minutes)**, or press **Pull
latest & rebuild**. Check that the branch is selected and its auto-rebuild is not
paused (**Pause auto-rebuild** / **Resume auto-rebuild** on the branch page).
