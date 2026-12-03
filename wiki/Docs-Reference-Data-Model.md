<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Data model

The Previewer's own database (`POSTGRES_DB`, `previewer` by default) has
twelve tables, all defined in `previewer/models.py` with SQLAlchemy 2 and
created by the Alembic migrations in `migrations/versions/` (plus Alembic's
own `alembic_version`). Times are stored
with their time zone (UTC).

The preview databases are not part of this model: each build gets its own
database on the same Postgres server, owned by its own role `pv_b<build id>`
(see [A build, step by step](Docs-How-It-Works-Build-Pipeline)), and the
ready-made base databases are owned by the superuser.

## Overview

```text
github_credentials ◄─────────────┬───────────────────┬──────────────────────┐
   (one is_default)              │ credential_id     │ credential_id        │ enterprise_credential_id
                                 │                   │                      │
odoo_versions ◄── default_odoo_version ── projects ──┼── project_dependencies (repos on the addons path,
   (18.0, 19.0, 20.0)                     │   ▲      │      or the parts of a combined preview)
        ▲                                 │   │ module_set_id
        │ odoo_version_override           │   └──── module_sets (named module lists of a project)
        │                                 │              ▲
        └────────────────────────── branches ────────────┘ module_set_id
                                          │
                                       builds ◄──── jobs (build_id, branch_id: SET NULL)

users       settings       scheduler_state       db_templates        (no relationships)
```

Deleting a project deletes its branches, builds, dependencies and module sets
(`ON DELETE CASCADE`). Deleting a Git credential sets the references to it to
NULL, which means "the default credential" (or, for a dependency, "the
project's"). A job outlives the build or branch it was for: the references
become NULL, which is why the `delete` job carries a snapshot payload.

## Tables

### `users`

People who can sign in. There are no roles.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `email` | string(255) | Unique. Stored in lower case; sign-in matches case-insensitively |
| `name` | string(255) | |
| `password_hash` | string(255) | bcrypt. Empty for people created by Microsoft or GitHub sign-in: never matches a password |
| `active` | boolean | Inactive users cannot sign in, and their preview passes stop working |
| `created_at` | timestamp | |

### `github_credentials`

The Git credentials code is pulled with (**Git credentials** page).

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `name` | string(100) | Unique, for example `Default` |
| `username` | string(100) | GitHub username, for display and logs |
| `token_enc` | text | The token, Fernet-encrypted with `ENCRYPTION_KEY`. Never shown |
| `is_default` | boolean | Exactly one credential is the default |
| `checked_login`, `checked_at`, `check_error` | | Result of the last **Test** |
| `created_at` | timestamp | |

### `odoo_versions`

The Odoo versions builds can use. Seeded with 18.0, 19.0 and 20.0 by
`python -m previewer.cli seed`.

| Column | Type | Notes |
| --- | --- | --- |
| `version` | string(10) | Primary key, for example `18.0` |
| `docker_image` | string(255) | For example `odoo:18` |
| `demo_flag_on`, `demo_flag_off` | string(100) | Flags added to `odoo -i` for demo data on or off: Odoo 18 uses `--without-demo=all` for off; 19 and 20 use `--with-demo` for on |
| `enabled` | boolean | Disabled versions cannot be chosen |
| `enterprise_repo_url` | string(500) | Enterprise source for this version. Blank = `ENTERPRISE_REPO_URL` |
| `enterprise_branch` | string(100) | Blank = the version name |
| `enterprise_credential_id` | FK → `github_credentials` | NULL = the default credential. `ON DELETE SET NULL` |

### `projects`

A repository of custom modules, a combined preview or a Try Odoo preview.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key; also in the project's webhook URL |
| `name` | string(255) | |
| `slug` | string(63) | Unique. First part of every preview host |
| `kind` | string(10) | `repo` (a repository), `combo` (combined preview: no repository, its parts are its `project_dependencies`) or `plain` (Try Odoo: no code at all) |
| `repo_url` | string(500) | Empty for `combo` and `plain` |
| `credential_id` | FK → `github_credentials` | NULL = the default credential |
| `default_odoo_version` | FK → `odoo_versions` | Branches use it unless they override it |
| `edition` | string(20) | `community` or `enterprise` |
| `module_name` | string(100) | Technical name when the repository root is itself a module. Blank = the repository name |
| `modules_to_install` | text | Comma-separated. Blank = every module of the repository |
| `module_set_id` | FK → `module_sets` | The project's default module set; wins over `modules_to_install`. `ON DELETE SET NULL` |
| `install_demo_data` | boolean | |
| `auto_build_regex` | string(255) | New branches matching it start selected |
| `branch_exclude_regex` | string(255) | Branches matching it are not listed |
| `webhook_secret_enc` | string(255) | The webhook secret, Fernet-encrypted; read through the `webhook_secret` property |
| `preview_auth_required` | boolean | Previews need a dashboard sign-in (default on). Off = public client demo |
| `run_tests` | boolean | Run the project's own module tests during the install (default on) |
| `test_failure_mode` | string(10) | `warn` (start the preview with a warning) or `fail` |
| `test_tags` | string(500) | Odoo `--test-tags`. Blank = `/<module>` for each of the project's own modules |
| `post_commit_status` | boolean | Post build results to GitHub as commit statuses |
| `created_at` | timestamp | |

### `module_sets`

Named lists of modules on a project. Unique on (`project_id`, `name`).

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `project_id` | FK → `projects` | `ON DELETE CASCADE` |
| `name` | string(100) | |
| `modules` | text | Comma-separated |
| `description` | text | |
| `created_at` | timestamp | |

### `project_dependencies`

Other repositories placed on the addons path of every build of a project. For
a combined preview, these rows are its parts.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key; the key in `branches.dependency_branches` |
| `project_id` | FK → `projects` | `ON DELETE CASCADE` |
| `position` | integer | Order on the addons path |
| `repo_url` | string(500) | |
| `module_name` | string(100) | When the repository root is a module. Blank = the repository name |
| `credential_id` | FK → `github_credentials` | NULL = the project's credential |
| `branch_map` | JSON | Branch per Odoo version, for example `{"18.0": "main", "19.0": "v19"}`. A version not listed uses the branch named after it |
| `created_at` | timestamp | |

### `branches`

A Git branch of a project, as last seen on GitHub. A combined or Try Odoo
preview has exactly one row, named `combined`. Unique on (`project_id`,
`name`).

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `project_id` | FK → `projects` | `ON DELETE CASCADE` |
| `name` | string(255) | The Git branch name |
| `slug` | string(63) | Second part of the preview host |
| `host` | string(255) | Unique. The preview host, for example `payroll-v18.previewer.iswe.co.zm`. NULL while `host_conflict` is set |
| `host_conflict` | text | Why no host could be given (another branch has it) |
| `enabled` | boolean | **Selected** for building |
| `auto_rebuild` | boolean | Off = new commits are recorded but not built |
| `sticky` | boolean | Starred: listed under Main branches, never cleaned up as stale |
| `odoo_version_override` | FK → `odoo_versions` | NULL = the project's version |
| `modules_override` | text | Custom module list for this branch |
| `module_set_id` | FK → `module_sets` | Module set for this branch. `ON DELETE SET NULL` |
| `demo_data_override`, `run_tests_override` | boolean | NULL = the project's choice |
| `dependency_branches` | JSON | Branch override per dependency: `{"<dependency id>": "<branch>"}` |
| `last_commit_sha`, `last_commit_message`, `last_commit_author`, `last_commit_at` | | The head commit recorded by the last sync. **Rebuild** builds `last_commit_sha` |
| `deleted_at` | timestamp | When the branch disappeared from GitHub |
| `stale_since` | timestamp | When cleanup stopped it for having no commits or visits |
| `created_at` | timestamp | |

Effective values are worked out by properties: `effective_version`,
`effective_modules` (branch list > branch set > project set > project list),
`effective_run_tests`, `effective_demo`, `live_build` (the running or
sleeping build) and `latest_build`.

### `builds`

One attempt to turn one commit into a running preview.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key; in container (`pv-<id>`), role (`pv_b<id>`), database and log names |
| `branch_id` | FK → `branches` | `ON DELETE CASCADE` |
| `commit_sha` | string(40) | For a combined preview, a combined hash of its parts' heads |
| `odoo_version` | string(10) | The version at the time it was queued |
| `status` | string(20) | `queued`, `building`, `running`, `sleeping`, `failed`, `stopped` or `removed` ([transitions](Docs-Reference-Jobs#build-statuses)) |
| `container_id` | string(80) | The preview container, while it exists |
| `db_name` | string(63) | `<project>_<branch>_<sha7>_b<id>` |
| `host` | string(255) | Preview host when built |
| `image` | string(255) | The Odoo image used |
| `created_at`, `started_at`, `finished_at` | timestamp | Queued, claimed by a build thread, live or failed |
| `last_accessed_at` | timestamp | Last visit, read from Traefik's access log. Drives sleep and stale cleanup |
| `log_path` | string(500) | `DATA_DIR/logs/<id>.log` |
| `error_summary` | text | Short reason for a failure, the diagnosis headline first |
| `dependency_refs` | JSON | What was fetched besides the branch: `[{"name", "repo_url", "branch", "sha", "source"}]` |
| `install_plan` | JSON | `{"requested", "install", "core", "missing", "sources", "top_level"}`, saved before Odoo runs |
| `test_status` | string(10) | `passed`, `failed`, `skipped`, or NULL (not run yet) |
| `test_results` | JSON | Totals, failures with file, line, link and traceback, skipped tests |
| `diagnosis` | JSON | "Why it failed" findings, most useful first |

### `jobs`

The work queue between the web app and the worker. See
[Jobs and scheduled tasks](Docs-Reference-Jobs).

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key; jobs are claimed in id order |
| `type` | string(20) | `build`, `start`, `stop`, `wake`, `delete`, `sync` or `pull` |
| `payload` | JSON | Depends on the type |
| `status` | string(20) | Indexed. `queued`, `running`, `done`, `failed` or `cancelled` |
| `attempts` | integer | Times claimed |
| `run_after` | timestamp | Not claimed before this time (the disk guard moves it forward) |
| `error` | text | `<exception type>: <message>` of a failed job |
| `branch_id` | FK → `branches` | Indexed. `ON DELETE SET NULL` |
| `build_id` | FK → `builds` | `ON DELETE SET NULL` |
| `created_at`, `started_at`, `finished_at` | timestamp | |

### `settings`

Runtime settings changed on the **System** page: one row per saved key
(`key` string(100) primary key, `value` text). A key with no row uses its
default from `appsettings.defaults()`, partly from the environment. Secrets
end in `_enc` and are Fernet-encrypted. Every key is listed in
[Runtime settings](Docs-Reference-Settings).

### `scheduler_state`

The last run of each scheduled task, so a worker restart does not repeat a
nightly backup.

| Column | Type | Notes |
| --- | --- | --- |
| `name` | string(100) | Primary key: the task name, for example `backup` |
| `last_run_at` | timestamp | |
| `last_ok` | boolean | False when the task raised |
| `last_message` | text | The task's message or error (at most 2000 characters), shown on **System > Scheduled tasks** |

### `db_templates`

Ready-made base databases that builds copy instead of installing Odoo from
scratch (**System > Base databases**).

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `key` | string(200) | Unique: version, edition, demo choice, image id and Enterprise commit |
| `version`, `edition`, `demo`, `image`, `enterprise_ref` | | The parts of the key |
| `db_name` | string(63) | The template database |
| `modules` | text | Installed in it: `base`, plus `web_enterprise` for Enterprise |
| `status` | string(20) | `building`, `ready` or `failed` |
| `error` | text | Why making it failed |
| `created_at`, `last_used_at` | timestamp | Unused templates are pruned |

## Migration history

The migrations form one straight line. The app applies them at every start
(`alembic upgrade head` in `scripts/start-app.sh`), so an update needs no
manual step. All were written on 30 and 31 October 2026, when the Previewer
replaced the older app on branch `odoo`.

| # | Revision | Name | Changes |
| --- | --- | --- | --- |
| 1 | `15a984a12754` | initial schema | `users` (with a `role`), `odoo_versions`, `settings`, `projects` (with a per-project token and a JSON list of extra repositories), `branches`, `builds`, `jobs` |
| 2 | `3fd489e690ca` | branch sticky flag | `branches.sticky`; stars existing version branches and `main`/`master` |
| 3 | `45964aea4cbb` | project dependencies and branch selection | `project_dependencies` table, filled from the old JSON list; `branches.dependency_branches`; `branch_include_regex` renamed `auto_build_regex` |
| 4 | `7bb90db09597` | build dependency refs | `builds.dependency_refs` |
| 5 | `13f75e3c4f31` | branch auto rebuild | `branches.auto_rebuild` |
| 6 | `7ec3d1d99ded` | github accounts | `github_credentials` table; `credential_id` on projects and dependencies; Enterprise source columns on `odoo_versions`. Turns the old per-project and per-dependency tokens into credentials (the one matching `GITHUB_TOKEN` becomes the default), then drops the token columns |
| 7 | `36466f48ca60` | combined previews | `projects.kind` |
| 8 | `9a4d63dacb45` | module sets and install plan | `module_sets` table; `module_set_id` on projects and branches; `builds.install_plan` |
| 9 | `506dbda98091` | drop odoo 16 and 17 | Deletes the 16.0 and 17.0 versions where nothing uses them |
| 10 | `51c7d1e05fbb` | build diagnosis | `builds.diagnosis` |
| 11 | `7490b4cc11ed` | automation and templates | `db_templates` and `scheduler_state` tables; `branches.stale_since`; `projects.post_commit_status` |
| 12 | `d9f0ac7d4e23` | module tests | `projects.run_tests`, `test_failure_mode`, `test_tags`; `branches.run_tests_override`; `builds.test_status`, `test_results` |
| 13 | `b3c8e1f02a57` | encrypt webhook secrets | `projects.webhook_secret_enc`, filled by encrypting the old plain `webhook_secret`, which is dropped |
| 14 | `e5a2c7f913b4` | drop user roles | Drops `users.role`: every active user can do everything (**head**) |

Migrations 6 and 13 read `ENCRYPTION_KEY` (and 6 also `GITHUB_TOKEN` and
`GITHUB_USERNAME`) while upgrading.

## Making a migration

Change `models.py` and add a migration in the same commit:

```bash
docker compose run --rm app alembic revision --autogenerate -m "short description"
```

Then read the generated file in `migrations/versions/` and fix it by hand
where needed: give new non-null columns a `server_default` so existing rows
get a value, and move data in the migration when a column changes meaning
(as migrations 3, 6 and 13 do). `docker compose up -d` (or a restart of
`app`) applies it; the test suite applies the whole chain to its own database
on every run.

```bash
docker compose exec app alembic current     # the revision the database is at
docker compose exec app alembic history     # the chain
```

Each migration has a `downgrade()`, but nothing runs it. Rolling the code back
with `scripts/update.sh <ref>` does not undo a migration: if the older code
lacks a migration the database already has, `alembic upgrade head` at start
cannot find that revision and the app does not start. Before rolling back
across a migration, run `alembic downgrade <revision>` with the newer code
first, and keep migrations compatible with the previous release where you
can.
