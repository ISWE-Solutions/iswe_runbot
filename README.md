# Odoo Branch Previewer

A self-hosted, Runbot-style service: every branch of a registered GitHub repo runs as its own
Odoo instance with its own web address, so anyone on the team can open any branch in a
browser and log in.

- Dashboard: `https://preview.example.com/`
- A preview: `https://payroll-v18.preview.example.com` (`<project>-<branch>.<domain>`)
- Friendly link: `https://preview.example.com/18.0/payroll/v18` redirects to the preview

The full specification is in [SPEC.md](SPEC.md). **Status:** Phase 1 and Phase 2 are done,
plus the Phase 3 items Enterprise addons, extra addon repos, GitHub commit statuses and Slack
alerts. Still open: anonymised client database templates, and a real server and domain.

## How it works

```text
browser ──► Traefik ──► app (FastAPI dashboard)          ◄── reads DB + log files
              │                     │ enqueues jobs
              │                     ▼
              │               Postgres 16  ◄── app DB + one DB per preview
              │                     ▲
              │                     │ claims jobs (FOR UPDATE SKIP LOCKED)
              │               worker ──► Docker: odoo:<version> containers
              └──────────────────────────► pv-<build-id> (one per running branch)
```

A build turns one commit into a running preview:

1. Fetch the repo into a bare mirror and export the commit. Extra addon repos and Odoo
   Enterprise (for enterprise projects) are fetched the same way.
2. Use `odoo:<version>`, or a small derived image if the repo has `requirements.txt`.
3. Find the modules to install: the configured list, or every module in the repo.
4. Create a fresh database with `odoo -i <modules> --stop-after-init` (20 minute limit), then
   check that every module really installed.
5. Start the preview container: 1.5 GB RAM, 1 CPU, a random master password, its own database
   only, and the database manager disabled.
6. Wait until `/web/login` answers. The build is then `running`.
7. Swap: remove the branch's previous build, including its database and files.

If a build fails, it is marked `failed` with the last error lines, and the previous preview
stays up.

## Run it locally (macOS or Linux with Docker)

Previews are served on `*.preview.localhost` over plain HTTP. Browsers and curl resolve
`*.localhost` to your machine, so no DNS setup is needed. Port 80 must be free.

```bash
cp .env.example .env          # then fill in SECRET_KEY (32+ characters), ENCRYPTION_KEY, POSTGRES_PASSWORD,
                              # DATA_DIR=<absolute path>/data, DOMAIN=preview.localhost
docker compose up -d --build  # also loads docker-compose.override.yml (live code reload)
docker compose exec app python -m previewer.cli create-user --email you@example.com
```

Open <http://preview.localhost> and sign in.

Pull the Odoo images once, or use **Odoo versions → Pull image** in the dashboard:

```bash
docker pull odoo:18 && docker pull odoo:19
```

## Add a project

First add a **Git credential** (**Git credentials → Add credential**: a GitHub username and a
read-only token, Contents + Metadata). The first one becomes the default.

Then **Projects → Add project**, fill in the form and press **Save and continue**. **Test
connection** checks the repository with the chosen credential first.

| Field | Notes |
| --- | --- |
| Name, Slug | The slug is the first part of every preview address (`<slug>-<branch>.<DOMAIN>`). Blank = made from the name. |
| GitHub repository URL | The repo of custom modules. |
| Git credential | Which credential pulls it; blank = the default credential. Stored encrypted, never shown. |
| Default Odoo version, Edition | Each branch can override the version. `enterprise` adds the Odoo Enterprise addons (per version on **Odoo versions**). |
| Module name | Only for repos whose root *is* a module (has `__manifest__.py`): its technical name, e.g. `payroll_zm`. Blank = repo name. |
| Modules to install | Blank = every module in the repo. Named module sets are on the project's **Modules** tab. |
| Auto-select new branches matching | Regular expression: new branches that match start selected for building (e.g. `^v18$`). |
| Hide branches matching | Regular expression: matching branches are not listed at all. |
| Install demo data | Odoo's demo data in every preview of the project. |

Modules from other repos go on the project's **Dependencies** tab: each dependency is a repo
(with its own credential if needed) and the branch to use per Odoo version; a version without an
entry uses the branch named after the version (`18.0`). Python packages that modules declare in
their manifest (`external_dependencies`) or in a `requirements.txt` are installed automatically.

The in-app **Manual** (sidebar → Help) covers every screen; see its Getting started book for
first-day paths and the Training manual for exercises.

Each preview's Odoo login is `admin` / `admin` (fresh database, sample data only).

## Users

There are no roles: every signed-in, active user can do everything. **Users** adds people,
resets passwords and deactivates accounts (you cannot deactivate yourself).

## Production install

One Ubuntu 24.04 server (8 cores, 32 GB RAM, 300 GB SSD) with Docker.

1. **DNS:** A records for `preview.<domain>` and `*.preview.<domain>` pointing to the server.
2. **Firewall:** open only ports 22, 80 and 443.
3. **Configure:** `cp .env.example .env` and set:
   - `DOMAIN=preview.<domain>`
   - `TLS_ENABLED=true`
   - `ACME_EMAIL`, `DNS_PROVIDER` and `DNS_API_TOKEN`, used for the wildcard Let's Encrypt
     certificate (DNS-01 challenge). Check that `docker-compose.prod.yml` maps your
     provider's variable.
   - `DATA_DIR=/srv/previewer`
   - The secrets and `ADMIN_EMAIL`.
4. **Install:** run `scripts/install.sh`. It creates the folders, builds and starts the stack,
   runs the migrations, and asks for the first user's password.

To start the stack by hand with HTTPS:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

**Backups:** back up only the app database, nightly. Preview databases are disposable.

```bash
docker compose exec -T postgres pg_dump -U previewer previewer | gzip > previewer-$(date +%F).sql.gz
```

**HTTPS terminated by a proxy in front:** keep `TLS_ENABLED=false` (Traefik serves plain HTTP)
and set `PUBLIC_HTTPS=true`. Previewer then builds `https://` links and OAuth redirect URIs,
and marks its cookies Secure.
Also set `TRUSTED_PROXY_IPS` to the proxy's address (e.g. `192.168.11.101/32`) so Traefik passes
its `X-Forwarded-Proto: https` on to the previews; otherwise Odoo builds `http://` links.

The proxy needs a site for `previewer.<domain>` and one for `*.previewer.<domain>` (wildcard DNS
record and wildcard certificate), both forwarding to this server's port 80 with `Host` kept.

**Updating:** on the server, run

```bash
sudo /opt/previewer/scripts/update.sh          # latest commit of the odoo branch
sudo /opt/previewer/scripts/update.sh <ref>    # another branch, tag or commit; also how you roll back
```

It downloads the commit from GitHub and replaces the code, keeping `.env`, `DATA_DIR` and the
logs. It then rebuilds, restarts (the migrations run on start) and waits until the app is
healthy. The running commit is stored in `REVISION` and each run is logged to `update.log`.
It does nothing when the server is already up to date. It also stops while a build is running,
because restarting the worker would fail that build; `--force` overrides both. A private repo
needs `GITHUB_TOKEN` in `.env`.

## Sign in with Microsoft / GitHub

The Previewer login page shows "Sign in with Microsoft" and "Sign in with GitHub" above the
email and password form. A provider that is not set up shows a greyed-out button. People who
sign in this way for the first time get an account with no password (disable it on the Users
page to lock them out).

Set both providers up while signed in on **System > Sign-in**: each card shows whether it is
ready, the exact redirect / callback URL to register (`https://` when `PUBLIC_HTTPS` or
`TLS_ENABLED` is on) and the fields below. A save applies at once, without a restart. Client
secrets are stored encrypted with `ENCRYPTION_KEY` and never shown again; a blank secret keeps
the saved one, and *Remove* clears it. The `.env` variables named below are the fallback: a
field left blank uses its `.env` value, marked "from server .env" on the page.

**Microsoft (Entra ID):** anyone in your tenant can sign in.

1. Entra admin center > App registrations > New registration. Supported account types:
   *Accounts in this organizational directory only* (single tenant). Redirect URI: platform
   *Web*, `https://<DOMAIN>/auth/microsoft/callback`.
2. Certificates & secrets > New client secret. Copy its *Value*.
3. On System > Sign-in (or in `.env`: `MICROSOFT_TENANT_ID`, `MICROSOFT_CLIENT_ID`,
   `MICROSOFT_CLIENT_SECRET`): the Directory (tenant) ID (a GUID, not a domain), the
   Application (client) ID and the secret's Value. The default delegated permissions
   (`openid`, `email`, `profile`) are enough.

**GitHub (OAuth App):** only active members of the organisation set on System > Sign-in
(fallback `GITHUB_SIGNIN_ORG`, default `ISWE-Solutions`) can sign in, using their primary verified email address.

1. ISWE-Solutions organisation > Settings > Developer settings > OAuth Apps > New OAuth App.
   Homepage URL `https://<DOMAIN>`, authorization callback URL
   `https://<DOMAIN>/auth/github/callback`.
2. Generate a new client secret.
3. On System > Sign-in (or in `.env`: `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`): the Client ID
   and the secret. These are unrelated to `GITHUB_USERNAME` / `GITHUB_TOKEN`, which pull code.

## Alerts

System → Alerts sends build alerts (a build fails, a failed branch is fixed, module tests start
failing or pass again) to every channel you set up: Slack, Microsoft Teams (a channel workflow
"Post to a channel when a webhook request is received"), Discord, Google Chat, any JSON webhook
(Mattermost, n8n, Zapier, your own service) and email addresses. Webhook URLs are stored
encrypted. Each channel has a **Send test** button.

## AI assistant (optional)

System → AI assistant switches on a small AI model that runs on this server (the `ollama`
service; nothing leaves the server). Failed builds then get **Explain this failure**: the model
reads the build's diagnosis and the end of its log and suggests a fix. Press **Download model**
once (`qwen2.5-coder:1.5b`, about 1 GB). It takes no memory from previews: it borrows the memory
set aside for a build (answers only between builds, model unloaded after each answer, new builds
wait for an answer in progress). `AI_MEMORY_LIMIT` in `.env` caps the service (3g).
Locally the service starts only with `docker compose --profile ai up -d`.

## Email

Open System → Mail and enter the SMTP server (for Microsoft 365: `smtp.office365.com`, port 587,
STARTTLS), the mailbox username and password, and the From address. The password is stored
encrypted. Use **Send test email** to check that the server can reach the mail server. Alerts
are sent through these settings.

## Operations

| Task | Command |
| --- | --- |
| Tests | `docker compose exec app pytest -q` |
| Worker logs | `docker compose logs -f worker` |
| Restart the worker after code changes | `docker compose restart worker` |
| Health | `curl http://preview.localhost/health` (reports the database, queue and worker heartbeat) |
| New migration | `docker compose run --rm app alembic revision --autogenerate -m "..."` |

Storage lives under `DATA_DIR`:

| Folder | Contents |
| --- | --- |
| `repos/` | Git mirrors |
| `builds/<id>/` | Exported code and `odoo.conf` |
| `filestore/<id>/` | Odoo data |
| `checkouts/` | Shared Enterprise exports |
| `logs/<id>.log` | Build and runtime logs |
| `logs/traefik/` | Traefik access log |

## End-to-end tests

Browser tests in [e2e/](e2e/README.md) run against a live stack; read-only by default.

```bash
cd e2e && PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm ci
E2E_CHROME=<path to chromium> npx playwright test      # E2E_WRITE=1 also creates and deletes a throwaway preview
```

## Automation (worker scheduler)

Shown with their last result on **System**; every value below is editable there.

| Task | When | What |
|---|---|---|
| poll | every 5 min | Sync every project (fallback for the GitHub webhook) |
| visits | 30 s | Read Traefik's access log; record each preview's last visit; empty the log once it passes 50 MB |
| sleep_idle | 1 min | Stop previews idle for 3 h (database kept); keep at most 25 running, capped to what fits in Docker's memory |
| disk_guard | 30 s | Hold new builds while less than 5 GB is free |
| cleanup_deleted / _stale / _builds | hourly / daily | Remove deleted branches after 24 h; stop branches with no commits or visits for 30 days (starred ones never), delete them after 60; drop failed logs after 14 days |
| cleanup_jobs | daily | Delete finished jobs older than 30 days (the poll alone adds hundreds a day) |
| prune_enterprise / prune_images / prune_db_templates | daily / weekly / 6 h | Remove unused Enterprise copies, this system's unused images (and untagged old app images), old ready-made databases |
| backup | daily | `pg_dump` of the app database to `DATA_DIR/backups/`, kept 14 days |

- **Webhook:** each project's Settings tab shows its own payload URL (`/api/webhooks/github/<id>`)
  and secret (events: push, create, delete). The signature is checked before anything else; the
  older shared URL `/api/webhooks/github` still works. GitHub cannot reach `*.localhost`, so
  locally the poll does the work.
- **Isolation:** previews and build containers run on their own Docker network
  (`previewer_previews`) with Traefik, Postgres and the worker, never next to the Docker socket
  proxy or the app. Each build connects to Postgres as its own role (`pv_b<build id>`), which owns
  only that build's database and cannot create databases or open any other one. On start the
  worker moves previews made by older versions to this setup (and locks the old shared role).
- **Memory:** the running limit is capped to what fits in Docker's memory: previews x memory per
  preview + builds x memory per build + `RESERVED_MEMORY` (2 GB). **Memory overcommit** on System
  allows more, betting previews stay below their limits.
- **Login on previews:** previews ask the dashboard first (Traefik forward-auth). A logged-in
  user gets a separate *preview pass* cookie; the dashboard session itself never reaches a
  preview. Turn **Previews require a dashboard login** off per project for client demos.
- **Sleep and wake:** visiting a sleeping preview shows "Waking up…" and starts it (about 10 s).
- **Speed:** builds copy a ready-made database (base, plus Enterprise core) for their version,
  edition and demo setting, then install only the project's modules.
- **Notifications:** turn on **Post build results to GitHub** per project (commit statuses on pull
  requests); paste a Slack incoming-webhook URL on System for failure and "fixed" messages.
- **Why it failed:** failed builds show the cause (XML, view, data, Python, dependency, memory…)
  with the file and line linked on GitHub.

## Known limits

- Anonymised client database templates (Phase 3) are not built.
- HTTPS, the wildcard certificate and webhooks from GitHub need the real server and domain.
- Previews started before an upgrade keep their old settings (for example no login check) until
  they are rebuilt.
