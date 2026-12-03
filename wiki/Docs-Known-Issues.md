<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Known issues and limits

Limits and known issues in the Previewer, each with the evidence for it in the
code or in the repository's own notes. File paths are in the
[`iswe_runbot`](https://github.com/ISWE-Solutions/iswe_runbot/tree/odoo)
repository, branch `odoo`. The code has no `TODO` or `FIXME` comments, so
everything here comes from reading the code, the tests, `README.md`
("Known limits"), `SPEC.md` and the manual.

Each entry says how sure it is:

- **Confirmed**: the code clearly does this.
- **Likely**: follows from the code, but not reproduced on the live server.
- **By design**: a deliberate choice with a cost worth knowing.

## Summary

| Issue | Status | Impact |
| --- | --- | --- |
| [Poll GitHub every 0 does not turn polling off](#poll-github-every-0-does-not-turn-polling-off) | Confirmed | Polls every minute instead of never |
| [Waking a stale preview from its own address](#waking-a-stale-preview-from-its-own-address) | Likely | "Sign in and wake it" may return to the same page |
| [Any request wakes a sleeping preview](#any-request-wakes-a-sleeping-preview) | Confirmed | Bots and link previews use memory |
| [A worker restart leaves GitHub statuses pending](#a-worker-restart-leaves-github-statuses-pending) | Confirmed | Pull requests show "pending" for good; no alert |
| [Previews can reach each other](#previews-can-reach-each-other) | Confirmed | Branch code can call other previews directly |
| [Public demos use the default Odoo login](#public-demos-use-the-default-odoo-login) | By design | Anyone with the link can sign in to Odoo |
| [Enterprise previews expire after about 30 days](#enterprise-previews-expire-after-about-30-days) | Likely | Long-lived starred branches need a rebuild |
| [The running limit is 20 at most with the defaults](#the-running-limit-is-20-at-most-with-the-defaults) | Confirmed | Setting 25 never gives 25 |
| [Builds have no CPU limit](#builds-have-no-cpu-limit) | Confirmed | Builds can slow running previews |
| [New limits apply only to new containers](#new-limits-apply-only-to-new-containers) | Confirmed | Rebuild or restart needed |
| [Alerts: no retry, no routing, no signature](#alerts-no-retry-no-routing-no-signature) | Confirmed | A missed alert stays missed |
| [No alerts about the server itself](#no-alerts-about-the-server-itself) | Confirmed | Worker down or disk full go unnoticed off-screen |
| [The wildcard certificate is renewed by hand](#the-wildcard-certificate-is-renewed-by-hand) | Confirmed | Every preview breaks if it lapses |
| [Backups stay on the same disk](#backups-stay-on-the-same-disk) | Confirmed | Lost with the VM |
| [Odoo images are never refreshed by themselves](#odoo-images-are-never-refreshed-by-themselves) | Confirmed | Old Odoo builds until **Pull image** |
| [Everyone can change everything](#everyone-can-change-everything) | By design | No admin-only settings |
| [AI answers are suggestions](#ai-answers-are-suggestions) | By design | A wrong fix if nobody checks the log |
| [An AI answer can overlap a build that just started](#an-ai-answer-can-overlap-a-build-that-just-started) | Likely | Both use memory at once for about a minute |
| [Nothing checks that the AI model fits in the build memory](#nothing-checks-that-the-ai-model-fits-in-the-build-memory) | Confirmed | A large model with few build slots can overcommit memory |
| [A shared Ollama server can hold builds](#a-shared-ollama-server-can-hold-builds) | Likely | Builds wait while another client's model is loaded |
| [A model download cut short looks stuck](#a-model-download-cut-short-looks-stuck) | Likely | **Download model** stays hidden |
| [Smaller limits](#smaller-limits) | Mixed | See the list |
| [Notes in the repository that are out of date](#notes-in-the-repository-that-are-out-of-date) | Confirmed | Do not trust these lines |
| [Not built](#not-built) | | Anonymised client databases |

## Behaviour that differs from what the screen says

### Poll GitHub every 0 does not turn polling off

**Confirmed.** The help text on System → Settings says "Fallback for webhooks;
0 turns polling off", and the manual says the same. The scheduler, though,
reads the interval as at least one minute, and `poll` itself never checks for
0. So setting **Poll GitHub every (minutes)** to `0` makes the worker queue a
sync of every project **every minute**, the opposite of what was meant. With
many projects that is many GitHub API calls and a fast-growing `jobs` table.

- Evidence: `previewer/worker/automation.py`, `_minutes()` returns
  `timedelta(minutes=max(1, …))`, and `poll()` has no off switch;
  `previewer/web/system_view.py`, `GROUPS` help text;
  `previewer/manual/user/06-system.md`.
- Workaround: to poll rarely, set a large number of minutes (for example
  1440 for once a day). Do not use 0.

### Waking a stale preview from its own address

**Likely.** A branch stopped as stale shows "Sign in and wake it" when its
address is opened. The page checks the dashboard session on the **preview's
own host**, but the dashboard session cookie is host-only on purpose and is
never sent to preview hosts. After signing in you are sent back to the preview
address, where the session is still not visible, so the same page should show
again.

- Evidence: `previewer/web/main.py`, `preview_host_dispatch` calls
  `waking.session_user(s, request.session)`; the `SessionMiddleware` there has
  `domain=None` ("host-only on purpose"). The test
  `tests/test_web_phase2.py::test_stale_preview_wakes_only_for_signed_in_users`
  passes because the test client sends the dashboard cookie with an
  overridden `Host` header, which a browser does not do.
- Workaround: open the branch in the dashboard and press **Wake**, which
  queues a `start` job for the stopped build.

### Any request wakes a sleeping preview

**Confirmed.** Opening the address of a **sleeping** preview queues a wake
without asking who is visiting, even when the project requires a dashboard
login. (The login check applies once the preview runs.) And every request to a
preview host counts as a visit, including ones redirected to sign-in. So
crawlers, link previews in chat apps and scanners can wake previews, keep them
awake and reset the stale clock, all of which use memory under the running
limit.

- Evidence: `previewer/web/main.py`, `preview_host_dispatch` (sleeping →
  `waking.request_wake` with no session check; only stale builds need a
  login); `previewer/worker/automation.py`, `read_new_visits` takes every
  access-log line with a `RequestHost`, whatever the status.

## Notifications

### A worker restart leaves GitHub statuses pending

**Confirmed.** When the worker restarts during a build, it marks the build
failed ("Worker restarted during the build") directly, without the usual
failure notification. So the GitHub commit status posted when the build
started stays **pending** on the pull request, and no "failed" alert is sent.

- Evidence: `previewer/worker/main.py`, `Worker.recover` sets `status =
  "failed"` and calls `pipeline.teardown`, but not
  `notify.build_event(…, "failed")`.
- Workaround: after a worker restart or an update, **Rebuild** branches whose
  builds were cut off.

### Alerts: no retry, no routing, no signature

**Confirmed.**

- **No retry.** A channel that times out (5 s for webhooks, 15 s for mail)
  or answers with an error misses that alert. The reason goes only to the
  worker log as a warning. Evidence: `previewer/alerts.py`, `deliver`.
- **No routing.** Every saved channel gets every alert of every project.
  Evidence: `alerts.targets` reads only global settings.
- **No signature.** The "Other (JSON webhook)" `POST` has no secret or
  signature header, so the receiver cannot tell it came from the Previewer.
  Use a hard-to-guess URL. Evidence: `alerts.deliver` posts with
  `httpx.post(url, json=…)` only.
- **Commit statuses** are not retried either (`previewer/worker/notify.py`,
  `_send`).

Details: [Notifications and webhooks](Docs-How-It-Works-Notifications).

### No alerts about the server itself

**Confirmed.** Alerts are sent only for builds. A stopped worker, a full disk,
a failing scheduled task (for example the backup) or an Odoo image that will
not pull shows only on the System page and in `/health`.

- Evidence: `alerts.deliver` is called only from `worker/notify.py` and the
  **Send test** route in `web/routes/admin.py`.
- Workaround: watch `/health` from outside (it reports the database, the
  queue and the worker heartbeat).

## Isolation and security

### Previews can reach each other

**Confirmed.** All previews and build containers share the
`previewer_previews` Docker network, which is an ordinary bridge network (not
`internal`). Branch code running in one preview can therefore open
`http://pv-<other id>:8069` directly, without going through Traefik and its
forward-auth check, and can reach the internet. The database is safe (each
preview's role can open only its own database), and the control network with
its secrets is out of reach. But Odoo's own login is the only thing protecting
another preview from such a call.

- Evidence: `docker-compose.yml`, `networks.previews` (no `internal: true`);
  `previewer/worker/docker_ops.py`, `run_preview` and `run_init` put every
  container on `preview_network`.
- Related: the Postgres server's default `postgres` maintenance database keeps
  Postgres's default `CONNECT` for everyone; the code revokes it only on the
  app database and on preview databases (`previewer/worker/pg.py`,
  `protect_app_database`, `_private`). That database holds no Previewer data.

More: [Isolation, memory and naming](Docs-How-It-Works-Isolation-And-Capacity#network-isolation).

### Public demos use the default Odoo login

**By design.** A fresh preview database has Odoo's default administrator
login, the same on every preview (see
[What is the Previewer?](Docs-Overview#the-words-it-uses)). When a project's
**Previews require a dashboard login** is off, for client demos, anyone with
the link reaches Odoo's sign-in page and can sign in with it.

- Evidence: `previewer/web/templates/_project_access.html` ("anyone with the
  link can open the preview (Odoo's own login still applies)"); `SPEC.md`,
  open decision "Odoo login on previews: shared … or a password per project?"
  is still unticked.
- Workaround: before sharing a public demo, change the Odoo administrator
  password inside that preview. A rebuild resets it.

### Everyone can change everything

**By design.** There are no roles. Every active user can change the System
settings, Git credentials, alert channels, sign-in settings and other users.
The only rule on the Users page is that you cannot deactivate yourself.

- Evidence: `CLAUDE.md` ("Users have no roles"); every route depends only on
  `deps.current_user`; migration `e5a2c7f913b4_drop_user_roles.py`.

## The AI assistant

The optional AI assistant is off until someone switches it on under
**System → AI assistant**. These entries matter only once it is on. How it
works: [Architecture](Docs-How-It-Works-Architecture#the-ai-assistant-optional).

### AI answers are suggestions

**By design.** The answers come from a small model (`qwen2.5-coder:1.5b` by
default) that sees only the diagnosis, the error summary, the install plan,
the traceback lines in the project's own code and the last 7,000 characters
of the log. It is told not to invent file, field, method or module names, but it can still be wrong or miss the cause when the
real error is earlier in the log. The page says so under every answer, and a
saved answer is shown to everyone who opens the build until someone presses
**Ask again**.

- Evidence: `previewer/ai.py`, `SYSTEM_PROMPT`, `LOG_TAIL_CHARS = 7000`;
  `previewer/web/templates/_ai_answer.html`.
- Workaround: check every answer against **Why it failed** and the **Log**.

### An AI answer can overlap a build that just started

**Likely.** The app checks that no build is `building` before it asks, and
the worker holds new builds only once Ollama reports a model **in memory**.
Between the two, while the model is still loading, a build thread can claim
a build. Then the model and that build use memory at the same time, for
about a minute.

- Evidence: `previewer/ai.py`, `check_build_slot` (counts builds with status
  `building`) and `model_loaded` (`GET /api/ps`);
  `previewer/worker/main.py`, `Worker.loop` checks `_ai_answering` only
  before claiming a job. Nothing locks the two checks together.
- Impact: small with the defaults (the `ollama` container is capped at
  `AI_MEMORY_LIMIT`), but it is memory the running-limit calculation does not
  count.

### Nothing checks that the AI model fits in the build memory

**Confirmed.** The assistant borrows the memory set aside for builds
(**Builds at the same time** × **Memory per build**), but nothing compares
that with `AI_MEMORY_LIMIT` (`3g`) or with the size of the chosen model.
Saving the AI tab checks only the format of **Model** and **Ollama address**.
The tab advises **Memory per build** of at least `3g` for
`qwen2.5-coder:3b`, but does not enforce it.

- Evidence: `previewer/web/system_view.py`, `save_ai`;
  `previewer/web/system_view.py`, `capacity_problem` and
  `previewer/capacity.py`, `fit` (no AI term).
- Workaround: keep `AI_MEMORY_LIMIT` no larger than **Builds at the same
  time** × **Memory per build**.

### A shared Ollama server can hold builds

**Likely.** The worker holds new builds while Ollama reports **any** model in
memory, not only the Previewer's. With **Ollama address** pointing at a
server other tools also use, builds wait whenever one of their models is
loaded.

- Evidence: `previewer/ai.py`, `model_loaded` returns
  `bool(_get(c, "/api/ps").get("models"))`.
- Workaround: keep the default address, the Previewer's own `ollama`
  service.

### A model download cut short looks stuck

**Likely.** **Download model** runs in a background thread of the app and
writes its progress to `DATA_DIR/ai/pull.json`. If the app restarts during
the download (for example during an update), the file keeps saying
"downloading". The **Status** card then keeps refreshing, shows the progress
bar and hides **Download model**, because it does not look at the age of the
file.

- Evidence: `previewer/ai.py`, `start_pull` and `_pull` (a daemon thread);
  `previewer/web/templates/_ai_status.html` (`downloading` comes only from
  `pull.json`).
- Workaround: a server admin deletes `/srv/previewer/ai/pull.json`; the
  button comes back.

## Capacity and resources

### The running limit is 20 at most with the defaults

**Confirmed.** Besides memory, the running limit is capped by Postgres
connections: (300 − 20) ÷ 12 − 3 builds = **20** previews. So the default
**Previews running at once** of 25 is never reached, however much memory the
server has. System → Settings checks only memory when you save, so it accepts
25; the **Previews** card shows the real cap.

- Evidence: `previewer/capacity.py`, `fit` (`by_conn`);
  `previewer/web/system_view.py`, `capacity_problem` calls `fit` without
  `max_connections`, while `running_cap` passes it;
  `tests/test_isolation.py::test_fit_respects_postgres_connections`.
- To raise it: fewer **Builds at the same time**, or a higher Postgres
  `max_connections` in `docker-compose.yml` (with a smaller
  `ODOO_DB_MAXCONN` as the alternative).

### Builds have no CPU limit

**Confirmed.** The install container `pv-<id>-init` gets a memory limit and a
time limit, but no CPU limit. Three builds at once can take every core, and
running previews (1 core each) and the dashboard slow down meanwhile.

- Evidence: `previewer/worker/docker_ops.py`, `run_init` passes `mem_limit`
  but no `nano_cpus` (`run_preview` passes both).

### New limits apply only to new containers

**Confirmed.**

- **Memory per preview** and **CPU cores per preview** are set when a
  container is created. Running and sleeping previews keep their old limits
  until the branch is rebuilt. Evidence: `docker_ops.run_preview`.
- **Builds at the same time** is read once when the worker starts. Evidence:
  `previewer/worker/main.py`, `Worker.run`. Restart the worker after changing
  it.
- `README.md`, "Known limits": "Previews started before an upgrade keep their
  old settings (for example no login check) until they are rebuilt."

### Odoo images are never refreshed by themselves

**Confirmed.** An `odoo:<version>` image is pulled the first time a build
needs it and then only when someone presses **Pull image** on Odoo versions.
There is no scheduled pull, so previews keep running the Odoo build of the day
it was first pulled.

- Evidence: `previewer/worker/docker_ops.py`, `ensure_image` pulls only on
  `ImageNotFound`; `pull` jobs are queued only by `web/routes/admin.py`,
  `pull_version`.

### Enterprise previews expire after about 30 days

**Likely.** Odoo Enterprise counts a 30-day expiry from a database's creation.
Copies of a ready-made base database get `database.expiration_date` set to 30
days from the copy. Starred branches never go stale, so a starred Enterprise
branch with no new commits can keep one database for more than 30 days and
reach Odoo's expiry notice. (Odoo's behaviour at expiry was not checked here.)

- Evidence: `previewer/worker/pg.py`, `reset_database_identity`;
  `previewer/worker/templates.py`, `MAX_AGE` ("Enterprise copies expire ~30
  days after creation").
- Workaround: **Rebuild** the branch.

### Smaller limits

- **Address clashes block a branch.** Two branches whose slugs give the same
  address (`feature/x` and `feature-x`) cannot both be built; the second is
  skipped with "Preview address … is already used by branch …". Branch slugs
  cannot be edited. Evidence: `previewer/worker/sync.py`, `_host_holder`.
- **Access-log lines can be lost.** Traefik's access log is emptied in place
  once over 50 MB; lines written between the read and the emptying are lost
  (a missed visit at worst). Evidence: `automation.trim_access_log`.
- **Mirrors of dependencies and Enterprise are never pruned.** Deleting a
  project removes its own mirror, but `repos/extra-*.git` and
  `repos/enterprise-*.git` stay. Evidence: `web/routes/projects.py`,
  `delete_project`; nothing in `worker/maintenance.py` touches `repos/`.
- **Job history is fixed at 30 days**, not a setting. Evidence:
  `maintenance.JOB_HISTORY`.
- **AI files are never cleaned up.** Saved answers
  (`DATA_DIR/ai/build-<id>.json`) stay after their build is deleted, and
  downloaded models stay in `DATA_DIR/ollama` after the model setting
  changes; the Previewer has no button to delete a model. Evidence: nothing
  in `worker/maintenance.py` or `worker/lifecycle.py` touches `ai/` or
  `ollama/`.
- **One alert at a time.** Channels are tried one after another inside the
  build thread, so slow channels hold a build slot for up to their timeouts.
  Evidence: `alerts.deliver`.
- **Polling interval floor.** `poll` runs at most once a minute; the
  scheduler ticks every 15 s, and tasks run one after another, so a slow task
  (backup, pruning) delays the others. Evidence: `worker/scheduler.py`.

## Operations

### The wildcard certificate is renewed by hand

**Confirmed** (operations note). HTTPS for `*.previewer.iswe.co.zm` uses a
wildcard certificate, which can only be proven through DNS. The DNS host has
no API, so each renewal needs a TXT record set by hand, about every 60 days
(the certificate lasts 90). If it lapses, the dashboard keeps working but every
preview shows a certificate error.

- Evidence: `previewer/manual/user/07-server.md`, "Renewing the wildcard
  certificate"; `deploy/proxy/`.
- Steps: [Proxy and wildcard certificate](Docs-Operations-Proxy-And-Certificate).

### Backups stay on the same disk

**Confirmed.** The daily backup is written to
`/srv/previewer/backups/` on the VM itself and only covers the Previewer's own
database. Losing the VM loses the backups, and they are useless without the
`ENCRYPTION_KEY` from `.env`.

- Evidence: `previewer/worker/maintenance.py`, `backup`;
  `previewer/manual/user/07-server.md`, "Backups".
- See [Backup and restore](Docs-Operations-Backup-And-Restore).

## Notes in the repository that are out of date

These lines in the repository disagree with the code on branch `odoo`:

| Where | Says | Code |
| --- | --- | --- |
| `README.md`, status line | "Still open: … a real server and domain" | Production runs at `previewer.iswe.co.zm` |
| `README.md`, "Known limits" | "HTTPS, the wildcard certificate and webhooks from GitHub need the real server and domain" | All three are in place in production |
| `SPEC.md`, Architecture notes and data model | Odoo 16.0 to 19.0 | 18.0, 19.0 and 20.0 (migration `506dbda98091_drop_odoo_16_and_17.py`) |
| `SPEC.md`, Security | Session cookie set on `.preview.<domain>` | Host-only `previewer_session`; previews get a separate `previewer_pass` cookie (`web/main.py`, `web/routes/forward_auth.py`) |
| System → Settings help, manual | "0 turns polling off" | It does not ([above](#poll-github-every-0-does-not-turn-polling-off)) |
| System → Alerts help, manual | JSON webhook fields end at `build_id` | `odoo_version` is sent too (`alerts.payload`) |
| `previewer/worker/pg.py`, `lock_shared_role` docstring | Refers to `worker.security.secure_legacy_builds` | The function is `worker/hardening.py`, `secure_legacy` |
| `previewer/worker/pg.py`, module docstring | "No preview role can … connect to any database but its own" | True for Previewer databases; the default `postgres` database is not locked ([above](#previews-can-reach-each-other)) |

## Not built

- **Anonymised client database templates** (Phase 3). Previews always start
  from fresh databases with or without demo data; copies of real client
  databases are out of scope until an anonymisation step exists. Evidence:
  `README.md`, "Known limits"; `SPEC.md`, Security, "Data".
- **GitLab** and other Git hosts. Only GitHub is supported (`previewer/github.py`
  uses the GitHub REST API; the webhooks expect GitHub's signature header).
