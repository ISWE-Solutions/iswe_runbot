<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Tests (pytest and Playwright)

The Previewer has two test suites:

| Suite | Where it runs | What it needs | Changes anything? |
| --- | --- | --- | --- |
| **pytest** (`tests/`) | Inside the `app` container | The local stack's Postgres | Only its own throwaway database `previewer_test` |
| **Playwright** (`e2e/`) | On your machine, in a headless Chromium | A running stack with some data, and a dashboard login | Read-only, unless you set `E2E_WRITE=1` |

pytest checks the code: the web app through FastAPI's test client, the worker
with Docker, GitHub and most of Postgres faked. Playwright checks a real stack
through a real browser, including Traefik, forward-auth and a running Odoo.

## pytest

### Running it

Start the [local stack](Docs-Development-Local) first. The development override mounts
`tests/` and `pytest.ini` into the `app` container, so edits apply without a
rebuild.

```bash
docker compose exec app pytest -q                                   # everything
docker compose exec app pytest -q tests/test_worker_sync.py         # one file
docker compose exec app pytest -q -k webhook                        # tests whose name matches
docker compose exec app pytest -q -m real_pg                        # only the tests that use real Postgres roles
docker compose exec -e TEST_DATABASE=previewer_test_x app pytest -q  # a second run at the same time
```

> [!WARNING]
> **Run pytest locally, not on the server**
>
> The tests create and drop a database on the same Postgres server as the
> app database. Never run them on the production server, and never point
> `TEST_DATABASE` at the app database (the suite refuses to start if you
> do).

`pytest.ini`:

| Option | Value | Meaning |
| --- | --- | --- |
| `testpaths` | `tests` | Where tests are collected |
| `pythonpath` | `.` | `previewer` imports from the repository root |
| `norecursedirs` | `fixtures node_modules .git` | The broken Odoo modules under `tests/fixtures` are never collected |
| `markers` | `real_pg` | Talks to the test Postgres server as the worker would (roles, databases) |

### The test database

`tests/conftest.py` gives every run its own database:

1. Drop and create `previewer_test` (or `TEST_DATABASE`) on the stack's
   Postgres server, connected as the app's superuser.
2. Run the Alembic migrations up to `head` on it, through
   `ALEMBIC_DATABASE_URL`, so every test run also checks the migration chain.
3. Point the app at it with `db.configure(url)` and seed the Odoo versions.
4. After each test, empty the tables (`TRUNCATE ... RESTART IDENTITY`), reset
   the Enterprise sources, delete the Git credentials and seed the versions
   again.
5. At the end, drop the database.

### Fixtures that apply to every test

| Fixture | Scope | Does |
| --- | --- | --- |
| `test_database` | session | Creates, migrates and finally drops the test database (above) |
| `clean_tables` | each test | Empties the tables after the test |
| `own_data_dir` | each test | Points `DATA_DIR` at a temporary folder, so tests never read the live worker's heartbeat, logs or files |
| `no_preview_roles` | each test | Makes `pg.ensure_role`, `drop_role`, `disable_login` and `create_empty_database` do nothing, unless the test is marked `real_pg` |
| `no_github` | each test | Replaces the GitHub HTTP client with one that raises "GitHub is offline in tests", and clears the GitHub cache in `deps` |

Plus `s`, a database session, for tests that ask for it.

### Helpers for web tests

`tests/test_web_app.py` holds the helpers the other web tests import:

| Helper | Does |
| --- | --- |
| `client()` | A FastAPI `TestClient` on `http://preview.localhost` that does not follow redirects |
| `user_client` (fixture) | A client signed in as an active user, sending the CSRF token in `X-CSRF-Token` on every request |
| `csrf_of()`, `login()` | Read the CSRF token from a form; sign in through `/login` |
| `make_user()`, `make_account()`, `make_project()`, `make_branch()` | Insert a user, a Git credential, a project (`payroll`, Odoo 18.0) and a branch with a commit |

Other files add their own: `make_combo()` in `test_web_combos.py`,
`make_tested_build()` in `test_web_tests.py`, `fake_github` in
`test_worker_sync.py` (a list of remote branches the test fills in).

### Fakes

No test talks to Docker, GitHub, Microsoft, an SMTP server or Ollama. Tests replace
the functions at the edge with `monkeypatch`:

| Outside system | Faked with |
| --- | --- |
| Docker | `docker_ops.client`, `run_init`, `ensure_image`, `wait_healthy`, `get_container`, `stop_container` and friends; `FakeCtr` objects for containers in `test_isolation.py` |
| Build steps | `pipeline._prepare`, `_fetch_dependencies`, `build_dir`, `filestore_dir`; `gitmirror.fetch_mirror`, `enterprise_checkout`, `has_commit` |
| Postgres superuser work | `pg.*` functions in `templates` and `pipeline` (`module_states`, `create_from_template`, ...). Only `test_worker_pg.py` (`real_pg`) creates real roles and databases, all prefixed `pvtest_` and dropped afterwards |
| GitHub | `github.list_branches`, `fill_commit_details`, `branch_head`, `branch_exists`, `test_connection`, `create_commit_status` |
| Sign-in providers | `sso._post` and `sso._get` (`FakeHTTP` in `test_web_sso.py`) |
| Mail and alerts | `FakeSMTP` in `test_web_mail_settings.py`; `alerts.httpx.post` |
| Ollama | `ai.httpx.get`, `post` and `stream` with small fake responses, or `ai.ask`, `ai.status` and `ai.model_loaded` themselves (`test_ai.py`) |
| Build logs | `tmp_logs` keeps logs in a temporary folder (test build ids would clash with real ones) |

`test_gitmirror.py` is the exception: it runs real `git` (installed in the
image) against a bare repository it makes in a temporary folder, with no
network.

### Real Odoo logs as fixtures

The failure diagnosis and the test-result parser are checked against real
Odoo output, not invented strings:

| Folder | Contents |
| --- | --- |
| `tests/fixtures/broken_modules/diag_*` | Ten deliberately broken modules: `access`, `bad_field_data`, `missing_dep`, `model_error`, `py_import`, `py_lib`, `py_syntax`, `view_field`, `xml_syntax`, `xmlid` |
| `tests/fixtures/test_modules/diag_tests` | A module with passing and failing tests |
| `tests/fixtures/odoo_logs/<version>-<case>.log` | The log of installing each of them on Odoo 18.0, 19.0 and 20.0, plus `*-tests*.log` test runs |

`scripts/capture_odoo_logs.sh <version>` regenerates the logs for one Odoo
version: with the local stack running, it installs each broken module in a
fresh database owned by a throwaway role, the way a build does, and saves the
log. When you teach `diagnose.py` a new kind of failure, add a broken module
and its logs first (a `CLAUDE.md` rule).

### What is covered

35 test files, about 390 test functions (more cases with
`pytest.mark.parametrize`):

| Area | Files | Covers |
| --- | --- | --- |
| Core modules | `test_naming`, `test_modules`, `test_deps`, `test_jobs`, `test_diagnose`, `test_testresults`, `test_gitmirror` | Slugs, hosts and database names (63-character limit); install plans and missing dependencies; dependency branch resolution; queue and superseding; diagnosis of every fixture log; test-result parsing; Git mirrors and exports |
| Dashboard | `test_web_app`, `test_web_board`, `test_web_tabs`, `test_web_delete`, `test_web_modules`, `test_web_deps`, `test_web_combos`, `test_web_plain`, `test_web_accounts`, `test_web_tests`, `test_web_why` | Sign-in, CSRF, every page and form, the board, notebook tabs, deleting builds, auto-rebuild, module sets, dependencies and the pre-build check, combined previews, Try Odoo, Git credentials and Enterprise sources, module test results, "Why it failed" |
| Phase 2 web | `test_web_phase2` | GitHub webhooks and signatures, forward-auth and the preview pass, wake-on-visit, the System page |
| Settings screens | `test_web_signin_settings`, `test_web_sso`, `test_web_mail_settings` | System > Sign-in (secrets encrypted, `.env` fallback), the Microsoft and GitHub sign-in flows, System > Mail and readable mail errors |
| Manual | `test_web_manual` | Every screen, System tab, setting and alert channel is in the User manual; ids and links resolve; diagrams have titles; `wiki/*.md` match; the Help link finds its section |
| Worker | `test_worker_pipeline`, `test_worker_modules`, `test_worker_templates`, `test_worker_tests`, `test_worker_diagnosis`, `test_worker_sync`, `test_worker_notify`, `test_worker_automation`, `test_worker_maintenance`, `test_worker_pg` | The build pipeline step by step, install planning, database templates, module tests in `warn` and `fail` mode, diagnosis on every failure path, branch sync, commit statuses and alerts, poll, visits, sleep, running limit, disk guard, cleanup, pruning and backups, per-build Postgres roles |
| Isolation | `test_isolation` | Own role per build, the previews network, the memory-fitted running limit, the start-up check, webhook signatures, the required `SECRET_KEY` |
| AI assistant | `test_ai` | Off by default and the running limit unchanged when switched on; no answer while a build runs, and the worker holds builds while a model is loaded (but never while the assistant is off); the System tab saves and validates; Ollama status, model download progress and failure; plain errors and one question at a time; `keep_alive: 0`; the prompt's contents, its rules and the traceback lines in the project's own code, and the log-tail limit; answers saved with the build and HTML in them escaped; busy and not-failed builds |

After editing the in-app manual (`previewer/manual/`), run
`docker compose exec app python -m previewer.cli manual-wiki`, or
`test_web_manual` fails because the wiki copies differ.

Not covered by pytest: real Docker containers, real Odoo installs, real
GitHub calls and Traefik routing. The Playwright suite and a real build cover
those.

## The Playwright suite

The browser tests in `e2e/` run against a **running** stack: local by default,
or any other with `E2E_BASE_URL`. They find what to test (running previews,
failed builds, projects) from the board and the Projects page, and skip a
check when there is nothing to check, for example when no build has failed.

### Setup

You need Node.js and npm. The suite pins `@playwright/test` 1.64.0.

```bash
cd e2e
PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm ci   # no browser download; use E2E_CHROME
# or
npm ci && npx playwright install chromium   # Playwright's own browser; no E2E_CHROME needed
```

Give the suite a dashboard login. The password is read from the environment
only and is never committed:

```bash
read -rs E2E_PASSWORD && export E2E_PASSWORD   # type the password of E2E_EMAIL
```

| Variable | Default | Use |
| --- | --- | --- |
| `E2E_BASE_URL` | `http://preview.localhost` | Dashboard URL of the stack under test |
| `E2E_EMAIL` | `admin@preview.localhost` | Dashboard login |
| `E2E_PASSWORD` | none (required) | Its password. The suite stops at once without it |
| `E2E_CHROME` | unset | Path to a Chromium binary to use instead of Playwright's own |
| `E2E_WRITE` | unset | `1` also runs the test that creates and deletes its own preview |

### Running it

```bash
cd e2e
E2E_CHROME=<path to chromium> npx playwright test   # read-only suite, about a minute
E2E_WRITE=1 npx playwright test                     # plus the write test
npx playwright test tests/board.spec.js             # one file
```

`npm test` and `npm run test:write` do the same as the first two lines.

For the fullest run locally, have at least one running preview, one failed
build and one combined preview on the stack.

> [!WARNING]
> **The write test on the live server**
>
> The read-only suite is safe against `https://previewer.iswe.co.zm`. The
> write test builds a plain Odoo 18 preview there, which takes memory from
> the team on a small shared server; run it locally.

### How it is set up

`e2e/playwright.config.js`:

| Setting | Value |
| --- | --- |
| Projects | `setup` runs `auth.setup.js`, which signs in once and saves the session to `.auth/admin.json`; `e2e` runs every other file with that session |
| Workers, retries | 1 worker (one shared live stack), no retries |
| Timeouts | 60 s per test, 10 s per `expect` |
| Browser | Headless, 1440 × 900 |
| On failure | Screenshot (`only-on-failure`) and trace (`retain-on-failure`) in `test-results/` |
| Reporters | `list` in the terminal, HTML in `report/` |

`tests/helpers.js` holds the sign-in, the "no sideways scroll" check, the
lookups of running previews and failed builds on the board, and
`walkServerTabs`, which clicks through every server-side tab and checks that
each changes the content.

### What it covers

| File | Checks |
| --- | --- |
| `auth.spec.js` | A wrong password is refused; sign in and out; a protected preview sends you to the dashboard sign-in and back, with the preview pass cookie (the dashboard session stays host-only); the Odoo login works |
| `board.spec.js` | Project tabs, the All / Main branches / Work branches filters, search, counters, and that the board fits at 1440 and 390 px |
| `layout.spec.js` | Every main page answers 200 with no sideways scroll at 390, 1440 and 1920 px; the tabs of Projects, a project, a combined preview, a branch, a build and branch settings switch their content; branch settings keep typed input across tabs |
| `failure.spec.js` | A failed build opens on **Why it failed** with a **How to fix** hint; **Jump to this line in the log** switches to the Log tab |
| `friendly.spec.js` | A friendly link redirects to its preview; a wrong version explains which version the branch runs |
| `system.spec.js` | The System summary cards and every tab |
| `write.spec.js` (`E2E_WRITE=1`) | **Try Odoo** → plain Odoo 18 Community → wait until running → open it through the preview pass → Odoo login → delete with the typed confirmation → the host answers 404 |

### Reports

```bash
npx playwright show-report report                            # the HTML report of the last run
npx playwright show-trace test-results/<test folder>/trace.zip   # step through a failed test
```

`node_modules/`, `report/`, `test-results/` and `.auth/` are ignored by Git.
`.auth/admin.json` holds a live dashboard session: don't share it.
