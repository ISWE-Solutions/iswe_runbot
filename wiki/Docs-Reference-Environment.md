<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Environment variables

Every environment variable the Previewer, its Compose files, its scripts and
its tests read: the name, the value used when it is not set, what it does,
and where it is read. Names are case-insensitive for the Python code.

For values that can be changed on the **System** page while the stack runs,
see [Runtime settings](Docs-Reference-Settings). For the values on the production server,
see [The production server](Docs-Operations-Production).

## How the values are loaded

- **`.env`** sits in the repository folder (in production `/opt/previewer`)
  and is never committed. `.env.example` is the template, with every
  variable and placeholder values.
- **Compose** reads `.env` twice: `env_file: .env` passes every variable to the
  `app` and `worker` containers, and `${VAR:-default}` in
  `docker-compose.yml` fills in values for Traefik, Postgres and the bind
  mounts.
- **Python** reads them with pydantic-settings in `previewer/config.py`
  (`Settings`). The image does not contain `.env` (`.dockerignore` leaves it
  out), so inside the containers the values come only from Compose.
- `get_settings()` is cached: each process reads the environment **once**, at
  start. After editing `.env`, run `docker compose up -d` so Compose recreates
  the containers; `docker compose restart` keeps the old environment.
- The variables marked *System default* only set the starting value of a
  System setting. Once someone saves that setting on the System page, the
  saved value in the `settings` table wins.

In the tables, **Read by** names files in the repository; `config` means the
value is reached through `get_settings()` from the modules listed.

## Address and HTTPS

| Variable | When unset | Meaning | Read by |
| --- | --- | --- | --- |
| `DOMAIN` | `preview.localhost` | The dashboard host. Previews are `<project>-<branch>.<DOMAIN>`, combined and Try Odoo previews `<slug>.<DOMAIN>`. The preview pass cookie is set on this domain | `config`: `web/main.py` (dashboard host vs preview host), `worker/sync.py` and the project, combined and Try Odoo routes (preview hosts), `routes/forward_auth.py`, `routes/auth.py`, `worker/notify.py` (build links); `docker-compose.yml` (Traefik `dashboard` router rule); `docker-compose.prod.yml` (certificate names); `scripts/install.sh` |
| `TLS_ENABLED` | `false` | Traefik serves HTTPS itself, with a Let's Encrypt wildcard certificate from `docker-compose.prod.yml`. Preview containers get `websecure` routes with TLS; links use `https`; cookies are Secure | `config`: `worker/docker_ops.py` (preview labels), `Settings.https`; `scripts/install.sh` and `scripts/update.sh` (add `docker-compose.prod.yml` when `true`) |
| `PUBLIC_HTTPS` | `false` | A proxy in front of the stack ends HTTPS and Traefik serves plain HTTP. Links and OAuth redirect URIs use `https`; cookies are Secure. Keep `TLS_ENABLED=false` with it | `config` (`Settings.https`): `web/main.py` (session cookie), `routes/forward_auth.py` (preview pass, redirects), `routes/auth.py`, `web/sso.py` |
| `TRUSTED_PROXY_IPS` | loopback only | Comma-separated addresses of the front proxy. Traefik keeps that proxy's `X-Forwarded-Proto: https`, so Odoo previews build `https://` links. Needed with `PUBLIC_HTTPS=true` | `docker-compose.yml` (Traefik `forwardedHeaders.trustedIPs`) |
| `ACME_EMAIL` | empty | Let's Encrypt account email | `docker-compose.prod.yml` only |
| `DNS_PROVIDER` | empty | Traefik DNS-01 provider name, for example `cloudflare` | `docker-compose.prod.yml` only |
| `DNS_API_TOKEN` | empty | The DNS provider's API token, passed to Traefik as `CF_DNS_API_TOKEN`, `DO_AUTH_TOKEN` and `HETZNER_API_KEY` | `docker-compose.prod.yml` only |

The last three are declared in `Settings` too but no Python code uses them.

## Secrets

| Variable | When unset | Meaning | Read by |
| --- | --- | --- | --- |
| `SECRET_KEY` | none: **required** | Signs the dashboard session cookie (`previewer_session`, which also holds the CSRF token) and the preview pass (`previewer_pass`). At least 32 characters and not a known weak value, or the app and the worker refuse to start. Changing it signs everyone out | `config.check_secrets()` from `web/main.py` and `worker/main.py`; `web/main.py` (session middleware); `routes/forward_auth.py` |
| `ENCRYPTION_KEY` | none: **required** for anything secret | A Fernet key (URL-safe base64 of 32 bytes). Encrypts Git tokens, webhook secrets, alert webhook URLs, sign-in client secrets and the SMTP password. Changing it makes them unreadable ("Cannot decrypt stored secret: ENCRYPTION_KEY changed?") | `security.py` (`encrypt`, `decrypt`), used by `models.py`, `credentials.py`, `alerts.py`, `mailer.py`, `web/sso.py`, `web/system_view.py`, and the migrations `7ec3d1d99ded` and `b3c8e1f02a57`; `scripts/install.sh` checks it is set |

Generate them with the commands in `.env.example` (see
[Running it locally](Docs-Development-Local#2-create-env)).

## Postgres

| Variable | When unset | Meaning | Read by |
| --- | --- | --- | --- |
| `POSTGRES_HOST` | `postgres` | Host of the shared Postgres server | `config`: `database_url` (app, worker, migrations), `worker/pg.py`, `worker/docker_ops.py` (`db_host` in each build's `odoo.conf`) |
| `POSTGRES_PORT` | `5432` | Its port | as above |
| `POSTGRES_USER` | `previewer` | The superuser: owns the app database, creates build roles and databases, makes database templates | `docker-compose.yml` (Postgres service, health check); `config`: `database_url`, `worker/pg.py`, `worker/templates.py`, `worker/hardening.py`, `worker/maintenance.py` (backup `pg_dump`); `scripts/update.sh`, `scripts/capture_odoo_logs.sh` |
| `POSTGRES_PASSWORD` | Compose refuses to start ("set POSTGRES_PASSWORD in .env") | The superuser's password. Postgres applies it only when the `pgdata` volume is first created | `docker-compose.yml`; `config`: `database_url`, `worker/pg.py`; `scripts/install.sh` checks it is set |
| `POSTGRES_DB` | `previewer` | The app database | `docker-compose.yml`; `config`: `database_url`, `worker/maintenance.py` (backup); `tests/conftest.py` (refuses to test on it); scripts |
| `ODOO_DB_USER` | `odoo` | The shared role older versions connected every preview as. Each build now has its own role `pv_b<id>`; the worker removes this role's rights (no CREATEDB) and its login once it owns no database | `config`: `worker/pg.py` (`lock_shared_role`) |
| `ODOO_DB_PASSWORD` | empty | Declared in `Settings` but not read anywhere | none |
| `ODOO_DB_MAXCONN` | `12` | Odoo's connection pool per preview (`db_maxconn`). Each build role's connection limit is this plus 4. Also caps the running limit against Postgres' `max_connections` (300) | `config`: `worker/docker_ops.py` and `worker/hardening.py` (`odoo.conf`), `worker/pg.py`, `worker/automation.py` |

## Docker and the data folder

| Variable | When unset | Meaning | Read by |
| --- | --- | --- | --- |
| `DATA_DIR` | `/srv/previewer` | Absolute host folder for `repos/`, `builds/`, `filestore/`, `checkouts/`, `logs/`, `templates/`, `backups/`, `cache/`, `ai/`, `ollama/` and `worker.heartbeat`. Mounted at the **same path** in the app and the worker; `ollama/` is mounted into the `ollama` container. May contain spaces | `docker-compose.yml` and the override (bind mounts, Traefik's log folder, the `ollama` models folder); `config`: `worker/*` (all storage), `ai.py` (saved answers, download progress), `routes/health.py` and `web/system_view.py` (heartbeat, disk); `scripts/install.sh` (creates the folders), `scripts/update.sh` (never deletes it) |
| `DOCKER_NETWORK` | `previewer_net` | The control network. The worker moves any preview container found on it to the previews network | `config`: `worker/hardening.py`. Must match the name in `docker-compose.yml` |
| `PREVIEW_NETWORK` | `previewer_previews` | The network preview and init containers join (with Traefik, Postgres and the worker). The worker refuses to start a preview if it is missing | `config`: `worker/docker_ops.py` (containers, Traefik label `traefik.docker.network`), `worker/hardening.py`. Must match the name in `docker-compose.yml` |
| `DOCKER_HOST` | `unix:///var/run/docker.sock` | How the worker reaches Docker | `config`: `worker/docker_ops.py` |

## Git and Enterprise

| Variable | When unset | Meaning | Read by |
| --- | --- | --- | --- |
| `GITHUB_USERNAME` (or `GITHUB_USER`) | empty | Username of the **Default** Git credential created on first start | `cli.py` (`seed`), migration `7ec3d1d99ded` |
| `GITHUB_TOKEN` | empty | Token of that credential. Used only while no credential exists yet; afterwards credentials are managed on **Git credentials**. `scripts/update.sh` also uses it to download the code when the repository is private | `cli.py` (`seed`), migration `7ec3d1d99ded`, `scripts/update.sh` |
| `ENTERPRISE_REPO_URL` | empty (the template sets ISWE's `enterprise_addons`) | Enterprise repository for an Odoo version that has none on **Odoo versions** | `config`: `credentials.py` (`enterprise_source`), `routes/admin.py` (shown as the fallback) |
| `PREVIEWER_REPO` | `ISWE-Solutions/iswe_runbot` | Repository `scripts/update.sh` downloads from | `scripts/update.sh` |

`GITHUB_TOKEN` pulls code. It is unrelated to `GITHUB_CLIENT_ID` and
`GITHUB_CLIENT_SECRET` below, which are for signing in.

## Sign-in fallbacks

These are only the fallback for fields left blank on **System > Sign-in**,
where the values are better set (saved in the database, secrets encrypted,
applied without a restart). See
[Sign-in with Microsoft and GitHub](Docs-Administration-Sign-In).

| Variable | When unset | Meaning | Read by |
| --- | --- | --- | --- |
| `MICROSOFT_TENANT_ID` | empty | Entra ID directory (tenant) ID, a GUID | `appsettings.py` (default), `web/sso.py` (`effective`), `web/system_view.py` |
| `MICROSOFT_CLIENT_ID` | empty | Application (client) ID | as above |
| `MICROSOFT_CLIENT_SECRET` | empty | Client secret value | `appsettings.py`, `web/sso.py` |
| `GITHUB_CLIENT_ID` | empty | GitHub OAuth App client ID | `appsettings.py`, `web/sso.py`, `web/system_view.py` |
| `GITHUB_CLIENT_SECRET` | empty | Its client secret | `appsettings.py`, `web/sso.py` |
| `GITHUB_SIGNIN_ORG` | `ISWE-Solutions` | Only active members of this GitHub organisation can sign in with GitHub | `appsettings.py`, `web/sso.py`, `web/system_view.py` |

## System defaults and capacity

*System default*: the starting value of the System setting named; see
[Runtime settings](Docs-Reference-Settings). They are read through `appsettings.py` by the
modules that use the setting.

| Variable | When unset | System setting | Used by |
| --- | --- | --- | --- |
| `MAX_CONCURRENT_BUILDS` | `3` | **Builds at the same time** (read when the worker starts) | `worker/main.py`, `worker/automation.py`, `web/system_view.py` |
| `MAX_RUNNING_PREVIEWS` | `25` | **Previews running at once** (capped to what fits) | `worker/automation.py`, `routes/admin.py`, `web/system_view.py` |
| `IDLE_SLEEP_HOURS` | `3` | **Sleep previews idle for (hours)**; `0` turns sleeping off | `worker/automation.py` |
| `PREVIEW_MEMORY_LIMIT` | `1536m` | **Memory per preview** | `worker/pipeline.py`, `worker/automation.py` |
| `PREVIEW_CPUS` | `1.0` | **CPU cores per preview** | `worker/pipeline.py` |
| `BUILD_MEMORY_LIMIT` | `2g` | **Memory per build** | `worker/pipeline.py`, `worker/automation.py` |
| `BUILD_TIMEOUT_MINUTES` | `20` | **Build time limit (minutes)** | `worker/pipeline.py` |
| `HEALTH_TIMEOUT_SECONDS` | `120` | **Start-up check time limit (seconds)** | `worker/pipeline.py`, `worker/lifecycle.py`, `worker/hardening.py` |

`.env.example` lists the first five plus `RESERVED_MEMORY` and
`AI_MEMORY_LIMIT`; the others work the same way.

| Variable | When unset | Meaning | Read by |
| --- | --- | --- | --- |
| `RESERVED_MEMORY` | `2g` | Memory kept free for Postgres, Traefik, the app and the worker when the running limit is fitted into the Docker host's memory. Not a System setting | `config`: `worker/automation.py` (`running_limit`), `web/system_view.py` |

## AI assistant

| Variable | When unset | Meaning | Read by |
| --- | --- | --- | --- |
| `AI_MEMORY_LIMIT` | `3g` | Memory cap (`mem_limit`) of the optional `ollama` container. Not part of the running-limit calculation: the assistant borrows the build memory (see [Isolation, memory and naming](Docs-How-It-Works-Isolation-And-Capacity#the-ai-assistant-borrows-a-build-slot)). Keep it within **Builds at the same time** × **Memory per build** | `docker-compose.yml` only (Compose reads it from `.env`; no Python code reads it) |

`AI_MEMORY_LIMIT` is in `.env.example`. A change applies when Compose
recreates the `ollama` container (`docker compose up -d`).

The container's own variables `OLLAMA_KEEP_ALIVE=0`,
`OLLAMA_MAX_LOADED_MODELS=1` and `OLLAMA_NUM_PARALLEL=1` are fixed in
`docker-compose.yml`, not in `.env`. Whether the assistant is on, which model
it uses and where Ollama is are runtime settings, not variables
([Runtime settings](Docs-Reference-Settings#ai-assistant)).

## Install, images and tests

| Variable | When unset | Meaning | Read by |
| --- | --- | --- | --- |
| `ADMIN_EMAIL` | empty | Email of the first user `scripts/install.sh` creates (it asks for the password). Declared in `Settings`, not read by Python | `scripts/install.sh` (required there) |
| `UVICORN_EXTRA` | empty | Extra Uvicorn options. The development override sets `--reload --reload-dir /app/previewer` | `scripts/start-app.sh` |
| `CSS_PATH` | `/app/build/app.css` | The built Tailwind CSS served at `/static/app.css`. Set in the `Dockerfile` | `web/main.py` |
| `PYTHONUNBUFFERED` | `1` (set in the `Dockerfile`) | Python output reaches `docker compose logs` at once | Python |
| `TEST_DATABASE` | `previewer_test` | The throwaway database pytest creates and drops; set a different name for parallel runs. Never the app database | `config`, `tests/conftest.py` |
| `ALEMBIC_DATABASE_URL` | the app database | Database the migrations run on. The tests set it to the test database | `migrations/env.py`, `tests/conftest.py` |
| `E2E_BASE_URL`, `E2E_EMAIL`, `E2E_PASSWORD`, `E2E_CHROME`, `E2E_WRITE` | see [Tests](Docs-Development-Testing#setup) | Playwright suite settings | `e2e/playwright.config.js`, `e2e/tests/*.js` |
| `PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD` | unset | `1` with `npm ci` skips downloading Playwright's browser | npm, Playwright |

## Minimal `.env`

| | Local | Production behind a front proxy |
| --- | --- | --- |
| Must set | `DOMAIN=preview.localhost`, `DATA_DIR`, `SECRET_KEY`, `ENCRYPTION_KEY`, `POSTGRES_PASSWORD` | the same with the real `DOMAIN`, plus `PUBLIC_HTTPS=true`, `TRUSTED_PROXY_IPS`, `ADMIN_EMAIL` for the install |
| Usually set | `GITHUB_USERNAME`, `GITHUB_TOKEN` | `GITHUB_USERNAME`, `GITHUB_TOKEN`, `ENTERPRISE_REPO_URL` |
| Leave alone | `TLS_ENABLED=false`, the network names, `POSTGRES_HOST`, `POSTGRES_PORT`, `DOCKER_HOST` | the same |
