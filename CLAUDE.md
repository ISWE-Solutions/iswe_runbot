# Odoo Branch Previewer — conventions

Runbot-style previews: every branch of a registered GitHub repo runs as its own Odoo
container at `<project>-<branch>.<DOMAIN>`. Spec: `SPEC.md` (Phase 1 = core previews).

## Layout

```
previewer/
  config.py        Settings from .env (pydantic-settings). DATA_DIR layout helpers.
  db.py            engine/session; db.configure(url) rebinds (tests)
  models.py        all tables; change together with a new Alembic migration
  naming.py        slug / host label / db name rules (63-char limit + 6-char hash)
  security.py      bcrypt, Fernet encrypt/decrypt (GitHub tokens, webhook secrets), random secrets
  capacity.py      how many previews fit in the Docker host's memory (pure)
  jobs.py          Postgres queue: enqueue, queue_build, claim (SKIP LOCKED), finish
  appsettings.py   runtime settings in the `settings` table, defaults from .env
  github.py        test_connection, list_branches, fill_commit_details, branch_exists
  deps.py          resolve(branch) -> dependency repos + branches; check() verifies on GitHub
  credentials.py   which Git credential pulls what: for_project, for_dependency, enterprise_source
  modules.py       install planning (pure): plan(), top_level(), explain(), odoo_dependency_errors()
  diagnose.py      why a build failed (pure): diagnose(log, mounts, signals) -> [Finding], headline()
  testresults.py   module test results from an Odoo log (pure): parse(log, mounts) -> TestReport
  gitmirror.py     bare mirrors under DATA_DIR/repos, export commits    (worker only)
  mailer.py        outgoing email over SMTP (System > Mail): config(), ready(), send() -> MailError
  alerts.py        build alerts (System > Alerts): Slack, Teams, Discord, Google Chat, JSON webhook, email
  ai.py            optional AI assistant (System > AI assistant): local Ollama model explains failed builds
  cli.py           python -m previewer.cli seed | create-user
  manual/          the Manuals library at /manual: user/NN-slug.md (User manual), getting-started.md, training.md
  web/             FastAPI app (main.py), routes, Jinja + HTMX templates, Tailwind
  worker/          python -m previewer.worker: job loop, build pipeline, Docker ops
migrations/        Alembic (runs on app start via scripts/start-app.sh)
tests/             pytest, run inside the app container
```

## Commands

```bash
docker compose up -d --build                 # whole stack (dev override auto-loaded)
docker compose exec app pytest -q            # tests (own throwaway DB, see tests/conftest.py)
cd e2e && E2E_CHROME=<chromium> npx playwright test   # browser e2e vs the live stack (E2E_WRITE=1 creates/deletes)
docker compose exec -e TEST_DATABASE=previewer_test_x app pytest   # parallel test runs
docker compose restart worker                # worker has no auto-reload
docker compose run --rm app alembic revision --autogenerate -m "..."
docker compose exec app python -m previewer.cli create-user --email you@x
```

Dashboard: http://preview.localhost (browsers and curl resolve `*.localhost` to 127.0.0.1).

## Rules

- Only the worker talks to Docker. The web app enqueues jobs and reads the DB and log files.
- Job payloads: `build {build_id}` (always via `jobs.queue_build`), `sync {project_id, rebuild?}`,
  `stop|start|wake {build_id}`, `delete {build_id, container_id, db_name, purge_log?}` (snapshot,
  since the build row may be gone; purge_log also removes the log), `pull {version}`.
- DATA_DIR is mounted at the same absolute path in app, worker and host, so paths the
  worker passes to `docker run` resolve on the host. It may contain spaces: never build
  shell strings from it; inside preview containers use fixed paths (`/mnt/src`, ...).
- Never log or render GitHub tokens. Decrypt only at the point of use, via `credentials`.
- Git credentials live in `github_credentials` (one `is_default`). Project account = its
  credential or the default; dependency = its credential or the project's; Enterprise per
  Odoo version = `odoo_versions.enterprise_repo_url/branch/credential` falling back to
  ENTERPRISE_REPO_URL / the version name / the default account. Use `Auth.label` in logs.
- Repos whose root is a module (has `__manifest__.py`) are exported to `src/<module_name>`;
  `module_name` defaults to the repo name (payroll_extension -> `payroll_zm`, bank -> `bank_zm`).
- Dependencies are `project_dependencies` rows. Branch for a build = branch override
  (`Branch.dependency_branches[str(dep.id)]`) > `dep.branch_map[version]` > branch named after the
  version. Always go through `deps.resolve` so the setup screens and the worker agree.
- Branch selection: sync lists every branch not matching `branch_exclude_regex`; only
  `Branch.enabled` ("selected") branches are built. New branches start selected only if they
  match `auto_build_regex`.
- `Branch.auto_rebuild` off: new commits are recorded but never build the branch (sync,
  and Phase 2 webhooks/polling); manual Rebuild still works. Deleting all of a branch's
  builds does not trigger a rebuild by itself.
- Rebuild = the recorded `last_commit_sha`. Pull latest & rebuild (`selection.pull_latest`) reads the
  head with `github.branch_head` and the project's credential, records it and always builds (combos:
  `sync {rebuild: true}`); it works without webhooks.
- Combined previews: `Project.kind == "combo"`, no repo of its own (`repo_url` ""). Its parts are
  its `project_dependencies`; its single Branch row is named `models.COMBO_BRANCH` and pins each
  part via `dependency_branches`. Host = `<slug>.<domain>` (`preview_host(..., combo=True)`).
  `last_commit_sha` / `Build.commit_sha` = `deps.combo_commit([(repo_url, head sha), ...])`.
  The `sync` job of a combo refreshes the parts' heads instead of listing GitHub branches.
- Modules to install, in order: branch modules_override > branch module_set > project module_set >
  project modules_to_install > auto (every module of the project repo; for combos, of all parts).
  `ModuleSet` = named collection on a project. The worker computes `modules.plan()` from the
  exported files before Odoo runs and saves `Build.install_plan`; missing dependencies fail the
  build with `modules.explain()`. The web side uses `deps.module_plan()` (same plan from GitHub).
- Python packages: after the install plan, `pipeline.python_requirements` merges every requirements.txt in
  the repos (root + one level) with `external_dependencies['python']` from the manifests of the modules
  being installed (incl. Enterprise); `docker_ops.ensure_image` builds one cached `previewer-odoo:<ver>-<hash>`
  image per package list (plain `odoo:<ver>` when there are none).
- Failure diagnosis: on every failed build the worker runs `diagnose.diagnose()` over the build
  log (with in-container mount -> repo/ref `Source`s for GitHub links, plus OOM/timeout/health
  `Signals`), saves `Build.diagnosis` and puts `diagnose.headline()` first in error_summary.
  Patterns come from real Odoo 18/19 logs in tests/fixtures/odoo_logs; add a fixture for new cases.
- Periodic work runs on the worker's scheduler thread (`worker/scheduler.py`): task modules
  `worker/automation.py` (poll, sleep idle, visit tracking, running limit, disk guard, stats) and
  `worker/maintenance.py` (cleanup, prune, backups) each export `TASKS = [Task(name, every, run)]`.
  Last runs live in `scheduler_state`; settings come from `appsettings` at every tick.
- Build events: the pipeline calls `worker/notify.build_event(build_id, "building"|"running"|"failed")`
  (GitHub commit status when `Project.post_commit_status`; alerts for failures, fixes and module tests
  newly failing / passing again via `alerts.targets(s)` + `alerts.deliver()` to every channel saved on
  System > Alerts: `*_webhook_url_enc` Fernet-encrypted, `alert_emails` through `mailer`). Neither may
  raise; one broken channel never stops the others.
- Loading feedback: `static/loading.js` + `#loading-bar` in base.html (CSS in theme.css) cover every
  page: full-page submits/links and user-started htmx requests spin their button and show the top bar;
  polling and `load` triggers stay silent. Mark file downloads with the `download` attribute.
- Previews: every preview router has the `previewer-auth@docker` forward-auth middleware (defined on
  the app service). `/auth/forward` decides per request from the host: allowed when the project has
  `preview_auth_required` off, or the request has a valid `previewer_pass` cookie (signed, on
  .DOMAIN, 12 h, issued by `/auth/preview-pass` to logged-in users). The dashboard session cookie
  stays host-only so code running in a preview can never use it on the dashboard.
- Sleep: a `sleeping` build has its container stopped but keeps database + filestore; a visit to its
  host reaches the dashboard catch-all, which shows "Waking up" and enqueues one `wake` job.
  Visits are read from Traefik's JSON access log into `Build.last_accessed_at`.
- DB templates (`db_templates`): builds copy a ready database (base + Enterprise core for that
  version/edition/demo/image/Enterprise commit) with its filestore instead of installing from
  scratch, when the `use_db_templates` setting is 1.
- Module tests: on by default (`Project.run_tests`, per-branch `run_tests_override`). The install
  runs with `--test-enable --test-tags <Project.test_tags or "/<own module>,...">` (own = the
  project repo's modules; for combos all parts' modules; plain previews have none -> skipped).
  Odoo exits 1 when tests fail even though every module installed: the worker tells that apart
  from an install failure, saves `Build.test_status` + `Build.test_results` (testresults.parse),
  and with `test_failure_mode` "warn" still starts the preview; "fail" fails the build (diagnosis
  kind "tests"). Formats come from real logs in tests/fixtures/odoo_logs/*-tests*.log.
- Isolation: preview and init containers join only `preview_network` (`previewer_previews`, with
  Traefik, Postgres and the worker); never put them on `docker_network`, where the socket proxy
  exposes every container's environment. Each build connects as its own role `pg.build_role(id)`
  (no CREATEDB) that owns only its database: the worker creates the role and the (empty or
  template-copied) database before Odoo runs, and `teardown` drops both. Templates are made by
  `pvt_<key hash>` roles, owned by the superuser, and copies are handed over with `pg.hand_over`.
  `worker/hardening.py` upgrades older previews at every worker start.
- Running limit: `automation.running_limit()` = the setting capped by `capacity.effective_limit`
  (host memory, `memory_overcommit`, Postgres connections). Call `automation.make_room` before
  starting any preview container.
- Webhooks: verify the signature on the raw body before parsing or looking anything up.
- Users have no roles: every signed-in, active user can do everything. Routes depend on
  `deps.current_user`; the only users-page rule is that you cannot deactivate yourself.
- Sign in with Microsoft / GitHub: `web/sso.py` (httpx only, state/nonce in the session, no
  logging of secrets or tokens) + `/auth/{microsoft,github}[/callback]` in `routes/auth.py`; users
  matched by email (case-insensitive), created with `password_hash=""` (never matches);
  `Settings.https` (`TLS_ENABLED or PUBLIC_HTTPS`) drives URLs and Secure cookies, Traefik only TLS_ENABLED.
  Provider settings: always `sso.effective()` per request (System > Sign-in rows in `settings`, secrets
  `*_client_secret_enc`, blank/no row = .env); forms and validation in `system_view.signin/save_signin`.
- Email: System > Mail stores `smtp_*` settings (`smtp_password_enc` Fernet-encrypted; validation in
  `system_view.save_mail`). Alerts call `mailer.send(s, to, subject, body)`; it raises `MailError` with a
  screen-ready message and never logs or renders the password.
- Manuals (`web/manual.py`, like the Helpdesk's): three books. User manual = `manual/user/NN-slug.md` parts
  (front matter `title`, `covers:` route paths, System tabs as `/admin/system?tab=x`); Getting started and Training
  manual = `manual/getting-started.md`, `manual/training.md`. Sections are `## Title {#id}` (ids unique across the
  library) with an optional `<!-- for: tester, developer, admin, server -->` line; links `[t](#id)` /
  `[t](manual:<book>#id)`; ```mermaid blocks start with `%% title: …`. `tests/test_web_manual.py` checks every
  screen, System tab, setting and alert channel is documented, links and ids resolve, and the manuals' `wiki/*.md`
  copies match: after editing the manual run `docker compose exec app python -m previewer.cli manual-wiki`, and
  `scripts/publish-wiki.sh` after pushing to update the GitHub wiki. The Help link on each page
  comes from `covers` (`manual.help_for`). New screen, field or behaviour = update the manual in the same change.
- Wiki technical pages (`wiki/Docs-*.md`, `wiki/Technical-Documentation.md`, `wiki/images/`) are copies of the
  Backstage TechDocs in `iswe-backstage/previewer` (edit those, never the copies): run
  `python scripts/techdocs_to_wiki.py [path/to/iswe-backstage/previewer]` (stdlib only; defaults to the checkout
  next to this one), then `manual-wiki`, so Home and `_Sidebar.md` list the index's sections.
- AI assistant (`ai.py`): off until `ai_enabled`; compose service `ollama` (control network only, models in
  DATA_DIR/ollama, dev: `--profile ai`). It borrows the build slot's memory, never the previews': answers only when no
  build is `building` (`ai.check_build_slot`), `keep_alive: 0` unloads the model after each answer, and the worker's
  build loop waits while `ai.model_loaded`. Explain this failure = `POST /builds/{id}/explain`: diagnosis + error
  summary + log tail -> `ai.ask` (one at a time, AIBusy otherwise), answer cached in DATA_DIR/ai/build-<id>.json. Model output is untrusted:
  render it only through `routes/builds._answer_html` (HTML outside code escaped).
- Build status values: queued, building, running, sleeping, failed, stopped, removed.
- Python 3.12, SQLAlchemy 2.0 style (`select()`), type hints, small modules, no comments
  that restate the code.
