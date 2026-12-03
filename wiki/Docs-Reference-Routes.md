<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# HTTP routes

Every route of the dashboard app (`previewer/web/`), grouped by router module
under `previewer/web/routes/`: 115 routes, plus the static files. The app has no OpenAPI
pages (`/docs`, `/redoc` and `/openapi.json` are turned off), and apart from
the webhooks, `/health` and the forward-auth check, every route serves the
dashboard's own HTML pages and HTMX fragments, not a public API.

## Rules for every route

| Rule | Detail |
| --- | --- |
| **Sign-in** | "Yes" below means the route depends on `deps.current_user`: the session must hold the id of an **active** user. Otherwise a normal request gets `303` to `/login?next=<path>`, and an HTMX request gets `401` with `HX-Redirect: /login`. There are no roles: any signed-in user can call any route |
| **CSRF** | Every `POST` must carry the session's CSRF token, as the form field `csrf_token` or the `X-CSRF-Token` header, or it gets `403`. The only exception is `/api/webhooks/`, which is authenticated by GitHub's signature instead |
| **Preview hosts** | A request whose `Host` is not `DOMAIN`, `localhost` or `127.0.0.1` never reaches these routes (except `/health`, `/static/`, `/auth/forward` and `/api/webhooks/`). It gets a preview status page: "No preview at …" (404), "Waking up…" (503) or the branch's status (503). See [Architecture](Docs-How-It-Works-Architecture#a-preview-with-no-running-container) |
| **Paths** | `{pid}` is a project id (a repository project, a combined preview or a Try Odoo preview), `{bid}` a branch id, `{build_id}` a build id, `{did}` a dependency id, `{sid}` a module set id, `{cid}` a Git credential id, `{uid}` a user id |
| **Responses** | Form posts answer `303` back to a page, with a flash message. Rows marked *HTMX* return a fragment for the page to swap in |
| **Order** | The friendly-link router is included last, so `/<version>/<project>/<branch>` never hides another route |

## health.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/health` | JSON: database reachable, job counts by status, worker heartbeat (age, Docker reachable, running jobs). `200` while the database answers, else `503`. A heartbeat older than 60 s shows as `"worker": {"ok": false}` but does not change the status code. Used by the `app` container's health check | No |

## auth.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/login` | Sign-in page: Microsoft, GitHub, then email and password | No |
| POST | `/login` | Check email and password, start the session, go to `next` | No |
| POST | `/logout` | End the session | No |
| GET | `/auth/microsoft` | Start Microsoft sign-in (state and nonce kept in the session) | No |
| GET | `/auth/microsoft/callback` | Microsoft returns here; the user is matched by email or created | No |
| GET | `/auth/github` | Start GitHub sign-in | No |
| GET | `/auth/github/callback` | GitHub returns here; organisation membership and primary verified email are checked | No |

## forward_auth.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/auth/forward` | Traefik's forward-auth check for every preview request. `204` when the project does not need a login or the request has a valid `previewer_pass` cookie of an active user; otherwise `302` to `/auth/preview-pass` on the dashboard | No (it checks the preview pass) |
| GET | `/auth/preview-pass` | For a signed-in user, set the `previewer_pass` cookie on `.<DOMAIN>` (12 hours) and redirect to `next`, which must be a preview URL. Not signed in: through `/login` first | Checked inside: redirects to `/login` |

## webhooks.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| POST | `/api/webhooks/github/{project_id}` | The payload URL shown on each project. Checks `X-Hub-Signature-256` with that project's secret before reading the body, then queues one `sync` for `push`, `create` and `delete` events. `ping` answers "pong". Bodies over 25 MB get `413` | No (GitHub signature) |
| POST | `/api/webhooks/github` | The older shared payload URL. The signature is checked against every project's secret; only projects whose own secret signed the request and that build from the repository are synced | No (GitHub signature) |

Answers: `401` for a missing or wrong signature, `400` for a body that is not
a webhook payload, `202` for an ignored event or repository, `404` (shared URL
only) when no preview builds from the repository.

## board.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/` | The Board: one row per branch with its latest builds. Query: `project`, `show` (`all`; `sticky` = Main branches; `dev` = Work branches), `q`, `page` | Yes |
| GET | `/board/rows` | *HTMX.* The rows and counters, polled to keep the board current | Yes |

## projects.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/projects` | Projects list, with tabs (`tab`), search and pages | Yes |
| GET | `/projects/new` | Add project form | Yes |
| POST | `/projects/new` | Create the project and queue its first `sync` | Yes |
| POST | `/projects/test-connection` | *HTMX.* Check the repository URL with the chosen credential | Yes |
| GET | `/projects/{pid}` | Project page with its tabs (`tab`: `branches`, `deps`, `modules`, `settings`), branch filters and pages | Yes |
| GET | `/projects/{pid}/edit` | Edit project form | Yes |
| POST | `/projects/{pid}/edit` | Save the project; after a slug change, running previews rebuild at their new address | Yes |
| POST | `/projects/{pid}/delete` | Delete the project with its branches, builds, previews and queued jobs | Yes |
| GET | `/projects/{pid}/branches` | *HTMX.* The branches table, filtered and paged | Yes |
| POST | `/projects/{pid}/branches/bulk` | Act on ticked branches: select, unselect, pause or resume auto-rebuild | Yes |
| POST | `/projects/{pid}/sync` | Queue a `sync` (list branches from GitHub now) | Yes |

## access.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| POST | `/projects/{pid}/access` | Save **Previews require a dashboard login** and **Post build results to GitHub**; clears the forward-auth cache | Yes |
| GET | `/projects/{pid}/webhook-secret` | *HTMX.* Reveal the project's webhook secret | Yes |
| POST | `/projects/{pid}/webhook-secret` | Make a new webhook secret (the old one stops working) | Yes |
| POST | `/projects/{pid}/tests` | Save the module test settings: run tests, failure mode (`warn` or `fail`), test tags | Yes |

## dependencies.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/projects/{pid}/deps/new` | Add dependency form | Yes |
| POST | `/projects/{pid}/deps/new` | Create the dependency | Yes |
| GET | `/projects/{pid}/deps/{did}/edit` | Edit dependency form | Yes |
| POST | `/projects/{pid}/deps/{did}/edit` | Save the dependency | Yes |
| POST | `/projects/{pid}/deps/{did}/delete` | Delete the dependency | Yes |
| POST | `/projects/{pid}/deps/{did}/move` | Move it up or down (order on the addons path) | Yes |
| POST | `/projects/{pid}/deps/branches` | *HTMX.* The per-version branch dropdowns, filled from GitHub | Yes |
| POST | `/projects/{pid}/deps/test` | *HTMX.* Test the dependency repository with its credential | Yes |
| POST | `/branches/{bid}/dep-branches/{did}` | *HTMX.* One dependency's branches, for the branch override on branch settings | Yes |

## modules.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/projects/{pid}/modules/available` | *HTMX.* Modules a branch can install (from GitHub). Query: `branch_id` | Yes |
| GET | `/projects/{pid}/modules/checkboxes` | *HTMX.* Module picker for the module set form, keeping `chosen` | Yes |
| POST | `/projects/{pid}/modules/plan` | *HTMX.* What a given selection would install | Yes |
| POST | `/branches/{bid}/plan` | *HTMX.* The install plan of the branch's current module choice | Yes |
| GET | `/projects/{pid}/module-sets/new` | Add module set form | Yes |
| POST | `/projects/{pid}/module-sets/new` | Create the module set | Yes |
| GET | `/projects/{pid}/module-sets/{sid}/edit` | Edit module set form | Yes |
| POST | `/projects/{pid}/module-sets/{sid}/edit` | Save the module set | Yes |
| POST | `/projects/{pid}/module-sets/{sid}/delete` | Delete the module set | Yes |
| POST | `/projects/{pid}/module-sets/default` | Choose the project's default module set | Yes |
| POST | `/projects/{pid}/module-sets/top-level` | One click: a module set of the top-level modules | Yes |

## branches.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/branches/{bid}` | Branch page with tabs (`tab`) and its builds (`page`) | Yes |
| POST | `/branches/{bid}/select` | Select for building (also **Check again**): dependency check, then queue a build if it passes | Yes |
| POST | `/branches/{bid}/unselect` | Unselect: the branch stops building | Yes |
| POST | `/branches/{bid}/toggle` | Select or unselect, whichever applies | Yes |
| POST | `/branches/{bid}/build-anyway` | Select and build without a passing dependency check | Yes |
| POST | `/branches/{bid}/check` | *HTMX.* Run the dependency check and show the results, changing nothing | Yes |
| POST | `/branches/{bid}/rebuild` | **Rebuild**: queue a build of the recorded commit | Yes |
| POST | `/branches/{bid}/pull-rebuild` | **Pull latest & rebuild**: read the head from GitHub, record it, queue a build | Yes |
| POST | `/branches/{bid}/version` | Change the branch's Odoo version; a selected branch rebuilds on a fresh database | Yes |
| POST | `/branches/{bid}/stop` | Queue a `stop` of the live preview | Yes |
| POST | `/branches/{bid}/wake` | Queue a `wake` (sleeping) or `start` (stopped) of the preview | Yes |
| POST | `/branches/{bid}/sticky` | Star or unstar the branch | Yes |
| POST | `/branches/{bid}/auto-rebuild` | Pause or resume auto-rebuild | Yes |
| POST | `/branches/{bid}/builds/delete` | Delete ticked builds, or every failed build (`all_failed=1`) | Yes |
| GET | `/branches/{bid}/settings` | Branch settings form: version, demo data, modules, tests, dependency branches | Yes |
| POST | `/branches/{bid}/settings` | Save branch settings; a change that affects the build queues a rebuild | Yes |

## builds.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/builds/{build_id}` | Build page: Why it failed, Log, Tests, Install plan, Details tabs (`tab`) | Yes |
| GET | `/builds/{build_id}/log` | *HTMX.* The log bytes after `offset`, appended to the page, plus the next poller | Yes |
| GET | `/builds/{build_id}/log/download` | The whole log as `build-<id>.log` | Yes |
| POST | `/builds/{build_id}/delete` | Delete the build: refused while building; a queued build is cancelled; otherwise a `delete` job removes its container, database, files and log | Yes |
| POST | `/builds/{build_id}/explain` | *HTMX.* **Explain this failure**: sends the build's diagnosis, error summary, install plan and the end of its log to the AI model and returns the **AI suggestion** box with the answer, saved as `DATA_DIR/ai/build-<id>.json`. Returns the box with a message instead when the assistant is off, the build did not fail, a build is running, another question is being answered, or Ollama cannot answer | Yes |

## combos.py

Combined previews and Try Odoo previews share these pages.

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/combos/new` | New combined preview form | Yes |
| POST | `/combos/new` | Create it; its parts are checked and its build is queued | Yes |
| GET | `/combos/part-row` | *HTMX.* An empty part row (`i` = row number) | Yes |
| POST | `/combos/part-row` | *HTMX.* Re-render a part row; picking a project prefills it and loads its branches | Yes |
| GET | `/combos/{pid}` | Combined or Try Odoo preview page with tabs (`tab`) | Yes |
| POST | `/combos/{pid}/parts` | Save the parts and their branches | Yes |
| POST | `/combos/{pid}/settings` | Save its settings; a change that affects the build rebuilds it | Yes |
| POST | `/combos/{pid}/refresh` | Queue a `sync` that checks the parts' latest commits | Yes |
| POST | `/combos/{pid}/delete` | Delete it (same as deleting a project) | Yes |

## plain.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/try` | **Try Odoo** form: version, edition, demo data, apps | Yes |
| POST | `/try` | Create a plain preview (**Create and build**) | Yes |

## accounts.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/admin/github-accounts` | **Git credentials** list, with search and pages | Yes |
| GET | `/admin/github-accounts/new` | Add credential form | Yes |
| POST | `/admin/github-accounts/new` | Create the credential (the first becomes the default) | Yes |
| GET | `/admin/github-accounts/{cid}/edit` | Edit credential form | Yes |
| POST | `/admin/github-accounts/{cid}/edit` | Save it (a blank token keeps the saved one) | Yes |
| POST | `/admin/github-accounts/{cid}/default` | Make it the default | Yes |
| POST | `/admin/github-accounts/{cid}/delete` | Delete it | Yes |
| POST | `/admin/github-accounts/{cid}/test` | *HTMX.* Who the token signs in as, its rate limit, and optionally whether it can read a repository | Yes |
| GET | `/admin/credentials` | Short address: `303` to `/admin/github-accounts` (the sidebar links here) | No |

## admin.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/admin/versions` | **Odoo versions** page | Yes |
| POST | `/admin/versions` | Add a version (image, demo flags) | Yes |
| POST | `/admin/versions/{version}` | Edit a version: image, demo flags, enabled | Yes |
| POST | `/admin/versions/{version}/enterprise` | Save the version's Enterprise source: repository, branch, credential | Yes |
| POST | `/admin/versions/{version}/enterprise/check` | *HTMX.* Check that the Enterprise source can be read | Yes |
| POST | `/admin/versions/{version}/pull` | Queue a `pull` of the version's image | Yes |
| POST | `/admin/versions/{version}/delete` | Delete a version nothing uses | Yes |
| GET | `/admin/users` | **Users** list, with search and pages | Yes |
| POST | `/admin/users` | Add a user with a password | Yes |
| POST | `/admin/users/{uid}` | Activate or deactivate (not yourself), or set a new password | Yes |
| GET | `/admin/system` | **System** page. `tab`: `previews`, `queue`, `tasks`, `templates`, `settings`, `alerts`, `sign-in`, `mail`, `ai`, `jobs`; `jtype` and `jstatus` filter **Recent jobs** | Yes |
| POST | `/admin/system/settings` | Save a group of System settings | Yes |
| POST | `/admin/system/sign-in/{provider}` | Save the `microsoft` or `github` sign-in settings | Yes |
| POST | `/admin/system/mail` | Save the SMTP settings | Yes |
| POST | `/admin/system/mail-test` | *HTMX.* Send a test email (sends a real message) | Yes |
| POST | `/admin/system/alerts/{channel}` | Save one alert channel | Yes |
| POST | `/admin/system/alerts/{channel}/test` | *HTMX.* Send a test alert to the channel (sends a real message) | Yes |
| POST | `/admin/system/ai` | Save the AI assistant settings (`ai_enabled`, `ai_model`, `ai_url`). `303` back to the tab, or `400` with the fields marked | Yes |
| POST | `/admin/system/ai/pull` | *HTMX.* **Download model**: starts the download in the background (one at a time) and returns the status card. Refused when Ollama is not reachable | Yes |
| GET | `/admin/system/ai/status` | *HTMX.* The **Status** card; polled every 3 s while a download runs | Yes |
| POST | `/admin/system/ai/test` | *HTMX.* **Try it**: asks the model one short question. Refused while a build is running | Yes |

## manual.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/manual` | The Manuals library. Query: `book`, `q` (search), `tab` | Yes |

## friendly.py

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/{version}/{project_slug}` | Friendly link to a combined or Try Odoo preview, for example `/19.0/payroll-bank`. A repository project redirects to its page | Yes |
| GET | `/{version}/{project_slug}/{branch}` | Friendly link to a branch, for example `/18.0/payroll/feature/x`. `302` to the preview when it runs on that version, to the branch page when it does not run, or a "runs on another version" page | Yes |

`{version}` only matches `<digits>.<digits>`, so these never catch other
paths. The branch part may contain `/`.

## Served by `main.py`

| Method | Path | Purpose | Sign-in |
| --- | --- | --- | --- |
| GET | `/static/app.css` | The Tailwind CSS built into the image (`CSS_PATH`); empty if missing | No |
| GET | `/static/...` | Files from `previewer/web/static/` | No |
