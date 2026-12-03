<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Code map and conventions

Where everything lives in the repository
([`iswe_runbot`](https://github.com/ISWE-Solutions/iswe_runbot/tree/odoo),
branch `odoo`), what each module does, and the rules the code follows. The
rules come from the repository's `CLAUDE.md`, which is the source; this page
explains them.

## The repository

```text
iswe_runbot/                    (branch odoo)
├── previewer/                  the Python package: shared modules, web app, worker
│   ├── web/                    FastAPI dashboard: routes, templates, static files
│   │   └── routes/             one router module per area
│   ├── worker/                 python -m previewer.worker: queue, pipeline, Docker, scheduler
│   └── manual/                 the in-app Manuals (Markdown)
├── migrations/                 Alembic: env.py and versions/
├── tests/                      pytest, plus real Odoo modules and logs under fixtures/
├── e2e/                        Playwright browser tests against a running stack
├── scripts/                    start-app, install, update, publish-wiki, capture_odoo_logs
├── deploy/proxy/               nginx site for the wildcard preview host on the front proxy
├── wiki/                       copies of the manuals for the GitHub wiki (generated)
├── docker-compose.yml          the production-shaped stack
├── docker-compose.override.yml local development only (auto-loaded)
├── docker-compose.prod.yml     Traefik's own HTTPS with Let's Encrypt (not used behind the pve01 proxy)
├── Dockerfile                  Tailwind CSS stage + Python 3.12 app image
├── requirements.txt            pinned Python packages
├── alembic.ini, pytest.ini     tool settings
├── tailwind.config.js          ISWE colours and the files Tailwind scans
├── .env.example                every setting, with placeholders
├── SPEC.md                     the original build specification (phases 1 to 3)
├── CLAUDE.md                   conventions for anyone (or any agent) changing the code
└── README.md                   short overview, local run, production notes
```

## `previewer/`: shared modules

These are imported by both the web app and the worker, unless marked.
Modules marked *pure* take data in and return data, with no database or
network, which makes them easy to test.

| Module | Job |
| --- | --- |
| `config.py` | `Settings` from environment variables (pydantic-settings), the `DATA_DIR` folder layout, `check_secrets()`, dashboard and preview URLs. See [Environment variables](Docs-Reference-Environment) |
| `db.py` | SQLAlchemy engine and sessions; `configure(url)` rebinds them (tests use it); `session_scope()` and the FastAPI `get_db` dependency |
| `models.py` | Every table. Change it together with a new Alembic migration. See [Data model](Docs-Reference-Data-Model) |
| `naming.py` | Slugs, host labels, database and container names, with the 63-character limit and a 6-character hash when cut |
| `security.py` | bcrypt password hashes; Fernet `encrypt`/`decrypt` with `ENCRYPTION_KEY`; random secrets |
| `capacity.py` | *Pure.* How many previews fit in the Docker host's memory, next to the builds and the reserve |
| `jobs.py` | The Postgres queue: `enqueue`, `queue_build`, `claim` (`FOR UPDATE SKIP LOCKED`), `finish`. See [Jobs and scheduled tasks](Docs-Reference-Jobs) |
| `appsettings.py` | Runtime settings in the `settings` table, with defaults from the environment. See [Runtime settings](Docs-Reference-Settings) |
| `github.py` | Minimal GitHub REST client: test a connection, list branches, read a branch head, fill in commit details, check a branch exists, read files and folders (manifests), post commit statuses |
| `deps.py` | Which other repositories and branches a build of a branch needs (`resolve`), the check on GitHub before a branch is selected (`check`), and the install plan from GitHub for the screens |
| `credentials.py` | Which Git credential pulls what: `for_project`, `for_dependency`, `enterprise_source` |
| `modules.py` | *Pure.* Install planning over manifests: `plan()`, `top_level()`, `explain()`, `odoo_dependency_errors()` |
| `diagnose.py` | *Pure.* Why a build failed: `diagnose(log, mounts, signals)` returns findings with file, line, GitHub link and a hint; `headline()` |
| `testresults.py` | *Pure.* Module test results from an Odoo log: `parse(log, mounts)` |
| `gitmirror.py` | *Worker only.* Bare mirrors under `DATA_DIR/repos`, commit exports, the shared Enterprise checkouts. Tokens pass only through `GIT_CONFIG_*` environment variables |
| `mailer.py` | Outgoing email over SMTP (System > Mail); `send()` raises `MailError` with a message fit for the screen |
| `alerts.py` | Build alerts to Slack, Teams, Discord, Google Chat, a JSON webhook and email (System > Alerts); `targets()` and `deliver()`, which never raises |
| `ai.py` | The optional AI assistant (System > AI assistant): `config()`, Ollama's `status()`, the model download (`start_pull`, `pull_progress`), `ask()` (one question at a time, else `AIBusy`), `build_prompt()` for **Explain this failure** (with `own_frames()`, the traceback lines in the project's own code), the saved answers, and the build-slot checks `check_build_slot()` (app) and `model_loaded()` (worker). See [Architecture](Docs-How-It-Works-Architecture#the-ai-assistant-optional) |
| `cli.py` | `python -m previewer.cli seed`, `create-user`, `manual-wiki` |
| `manual/` | The three Manuals books at `/manual`: `user/NN-slug.md` (User manual), `getting-started.md`, `training.md` |

## `previewer/web/`: the dashboard

| Module | Job |
| --- | --- |
| `main.py` | Builds the FastAPI app: the preview-host middleware (status, "waking up" and "no preview" pages for hosts with no running container), the session middleware (`previewer_session`, host-only), error handlers, `/static`, and the routers in order (friendly links last) |
| `deps.py` | Shared helpers: Jinja templates, `current_user` (the sign-in check), CSRF, flash messages, pagination (10 per page) |
| `views.py` | Small read helpers used by routes and templates (friendly paths, served version, GitHub links) |
| `selection.py` | Selecting branches to build, gated by the dependency check; Rebuild and Pull latest & rebuild |
| `waking.py` | Wake-on-visit: queue one `wake` job for a sleeping preview |
| `accounts.py` | Git credential choices for forms; Enterprise source status |
| `module_view.py` | Which modules a branch can install, and what a selection would install, for the screens |
| `failure_view.py` | "Why it failed" for the screens, including old builds diagnosed on the fly |
| `test_view.py` | Module test badges and the build page **Tests** tab |
| `system_view.py` | The System page: worker heartbeat, settings groups and their validation, Sign-in, Mail, Alerts and AI assistant forms (`ai_view`, `save_ai`) |
| `sso.py` | Sign in with Microsoft (OIDC) and GitHub (OAuth App, one organisation), with provider settings read per request |
| `manual.py` | The Manuals library: loads the books, search, the **Help for this page** link (`help_for`), the wiki copies |
| `routes/` | One `APIRouter` per area. Every route is listed in [HTTP routes](Docs-Reference-Routes) |
| `templates/` | Jinja templates; files starting with `_` are partials, often returned to HTMX requests |
| `static/` | `loading.js` (the loading bar and button spinners), `manual.js`, `theme.css`, `src.css` (the Tailwind input), `img/` |

## `previewer/worker/`: the worker

| Module | Job |
| --- | --- |
| `__main__.py`, `main.py` | The worker process: recovery at start, build threads, the `ops` thread, the scheduler thread and the heartbeat. Build threads wait while the disk is low or the AI model is loaded (`_ai_answering`) |
| `pipeline.py` | One commit to one running preview, in seven steps ([A build, step by step](Docs-How-It-Works-Build-Pipeline)); `teardown` |
| `docker_ops.py` | Every Docker call: images, init and preview containers, labels, health, logs, the previews network check. Only the worker imports it |
| `pg.py` | Superuser work on Postgres: per-build roles `pv_b<id>`, databases, template copies, ownership hand-over, locking the old shared role |
| `templates.py` | Ready-made base databases per version, edition, demo choice, image and Enterprise commit; their pruning task |
| `lifecycle.py` | The `stop`, `start`, `wake`, `delete` and `pull` jobs, and `sleep` |
| `sync.py` | The `sync` job: GitHub branches into the `branches` table, then queue builds; for a combined preview, refresh the parts' heads |
| `scheduler.py` | The scheduler loop and `Task(name, every, run)` |
| `automation.py` | Tasks: poll, visits, disk guard, sleep idle, stats; the running limit and `make_room` |
| `maintenance.py` | Tasks: cleanup of deleted, stale and old builds, old jobs; pruning of Enterprise copies and images; backups |
| `notify.py` | `build_event()`: GitHub commit statuses and alerts. Never raises |
| `hardening.py` | At every worker start, brings previews made by older versions up to the current isolation |
| `logs.py` | Build log files (`DATA_DIR/logs/<id>.log`) and the error summary |
| `requirements_filter.py` | Runs inside an Odoo image build: keeps only the Python packages that image lacks |

## Other folders

| Folder | Contents |
| --- | --- |
| `migrations/` | `env.py` (uses `ALEMBIC_DATABASE_URL` if set, else the app database) and `versions/`. The app runs `alembic upgrade head` at every start |
| `tests/` | `conftest.py`, the `test_*.py` files, and `fixtures/` with broken Odoo modules, a module with tests and real Odoo logs. See [Tests](Docs-Development-Testing) |
| `e2e/` | Playwright config, `tests/*.spec.js` and helpers |
| `scripts/` | `start-app.sh` (container entrypoint: migrate, seed, serve), `install.sh` (one-time server install), `update.sh` (server update and rollback), `publish-wiki.sh`, `capture_odoo_logs.sh` |
| `deploy/proxy/` | The nginx site for `*.previewer.iswe.co.zm` on the front proxy, and its notes |
| `wiki/` | Generated by `python -m previewer.cli manual-wiki`; `test_web_manual` checks it matches the manual |

## Where to make a change

| You want to | Change |
| --- | --- |
| Add a column or table | `models.py`, then generate a migration ([Data model](Docs-Reference-Data-Model#making-a-migration)) |
| Add a page or form | A router in `web/routes/`, a template, the manual part that `covers:` the route, a test in `tests/test_web_*.py` |
| Add a System setting | `appsettings.defaults()`, a group in `system_view.py`, the manual, and [Runtime settings](Docs-Reference-Settings) |
| Change what a build does | `worker/pipeline.py` (and `docker_ops.py` for Docker calls), tests in `test_worker_pipeline.py` |
| Add a periodic task | A `Task` in the `TASKS` list of `automation.py` or `maintenance.py` |
| Add a job type | `models.JOB_TYPES`, `Worker.handle()`, the right thread's type list in `worker/main.py`, `CLAUDE.md` |
| Recognise a new build failure | A broken module and its logs in `tests/fixtures`, then a pattern in `diagnose.py` |
| Change what the AI assistant is asked or sent | `ai.SYSTEM_PROMPT`, `ai.build_prompt` and `ai.own_frames`, the `explain` route in `web/routes/builds.py`, tests in `test_ai.py` |

## Conventions

These are the rules from `CLAUDE.md`, grouped.

### Architecture

- **Only the worker talks to Docker.** The web app enqueues jobs and reads
  the database and log files.
- **Job payloads** are fixed: `build {build_id}` (always through
  `jobs.queue_build`), `sync {project_id, rebuild?}`, `stop|start|wake
  {build_id}`, `delete {build_id, container_id, db_name, purge_log?}` (a
  snapshot, because the build row may already be gone), `pull {version}`.
- **`DATA_DIR` has the same absolute path** in the app, the worker and on the
  host, so paths the worker passes to `docker run` resolve on the host. It may
  contain spaces: never build shell strings from it, and use fixed paths
  inside preview containers (`/mnt/src`, `/mnt/extra/<n>`, `/mnt/enterprise`).
- **Periodic work** runs on the worker's scheduler thread; task modules export
  `TASKS = [Task(name, every, run)]`, and settings are read from `appsettings`
  at every tick.
- **Running limit**: call `automation.make_room` before starting any preview
  container.
- **Isolation**: preview and init containers join only `previewer_previews`,
  never the control network. Each build connects as its own role
  `pg.build_role(id)`, which owns only its database.
- **AI assistant**: off until `ai_enabled`. It borrows the build slot's
  memory, never the previews': it answers only when no build is `building`
  (`ai.check_build_slot`), `keep_alive: 0` unloads the model after each
  answer, and the worker's build loop waits while `ai.model_loaded`. Model
  output is untrusted: render it only through `routes/builds._answer_html`,
  which escapes HTML outside code.

### Secrets

- Never log or render GitHub tokens. Decrypt only at the point of use, through
  `credentials`. Use `Auth.label` in logs.
- Webhook secrets, alert webhook URLs, client secrets and the SMTP password
  are Fernet-encrypted (`*_enc` columns and settings), and never shown again.
- **Webhooks**: verify the signature on the raw body before parsing it or
  looking anything up.

### Behaviour that must stay consistent

- **Git credentials**: project = its credential or the default; dependency =
  its credential or the project's; Enterprise per Odoo version = the
  version's repository, branch and credential, falling back to
  `ENTERPRISE_REPO_URL`, the version name and the default credential.
- **Dependency branches**: branch override > the dependency's per-version
  branch > the branch named after the version. Always go through
  `deps.resolve`, so the setup screens and the worker agree.
- **Modules to install**: branch custom list > branch module set > project
  module set > project **Modules to install** > every module of the
  repository. The web side shows the same plan from GitHub
  (`deps.module_plan`) that the worker computes from files (`modules.plan`).
- **Branch selection**: sync lists every branch not matching the hide filter;
  only selected branches build; new branches start selected only if they
  match the auto-select filter. With auto-rebuild paused, new commits are
  recorded but not built.
- **Rebuild** builds the recorded commit; **Pull latest & rebuild** reads the
  head from GitHub first and always builds.
- **Build statuses** are exactly: queued, building, running, sleeping, failed,
  stopped, removed.

### Users and sign-in

- **No roles.** Every signed-in, active user can do everything. Routes depend
  on `deps.current_user`; the only rule on the Users page is that you cannot
  deactivate yourself.
- Sign-in providers are read with `sso.effective()` on every request (System >
  Sign-in values, else `.env`). Users are matched by email, case-insensitive;
  users created by Microsoft or GitHub sign-in have no password.
- The dashboard session cookie stays host-only; previews get the separate
  `previewer_pass` cookie.

### The manual

- A new screen, field or behaviour means updating the manual in the same
  change. Sections are `## Title {#id}` with ids unique across the library.
- After editing it, run `python -m previewer.cli manual-wiki`; after pushing,
  `scripts/publish-wiki.sh` updates the GitHub wiki.

### Code style

- Python 3.12, SQLAlchemy 2.0 style (`select()`), type hints, small modules.
- No comments that restate the code.
- Loading feedback comes from `static/loading.js`: polling and `load`
  triggers stay silent; mark file downloads with the `download` attribute.
