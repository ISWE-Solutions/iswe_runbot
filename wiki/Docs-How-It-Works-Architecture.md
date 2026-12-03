<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Architecture

The Previewer is one Docker Compose stack of five services, plus an optional
sixth (`ollama`, the AI assistant) and one container per preview that the
worker creates. This page describes each part, how requests reach the
dashboard and the previews, the job queue, the Git mirrors and the AI
assistant.

## The parts

| Service | Image | Does |
| --- | --- | --- |
| `traefik` | `traefik:v3.6` | Receives all web traffic on port 80. Routes the dashboard host to `app` and each preview host to its container, using Docker labels read through the socket proxy. Writes a JSON access log used to track visits. |
| `socket-proxy` | `tecnativa/docker-socket-proxy:0.3` | Gives Traefik read-only access to the Docker API (containers and networks, no POST) instead of the raw socket |
| `postgres` | `postgres:16` | The Previewer's own database `previewer` and one database per preview. Started with `max_locks_per_transaction=1024` and `max_connections=300` |
| `app` | `previewer-app:latest` (built from the repository) | FastAPI dashboard on port 8000: pages, forms, webhooks, sign-in, forward-auth for previews, friendly links, `/health`. Runs the Alembic migrations and seeds on start |
| `worker` | the same image, `python -m previewer.worker` | Claims jobs from the queue and runs them; talks to Docker through the real socket; runs scheduled housekeeping |
| `ollama` | `ollama/ollama:0.40.15` | Optional. Runs the small AI model that explains failed builds. Used only when **System → AI assistant** is switched on. See [The AI assistant](#the-ai-assistant-optional) |
| `pv-<build id>` | `odoo:<version>`, or `previewer-odoo:<version>-<hash>` with extra Python packages | One running Odoo per preview, created by the worker, not listed in Compose |
| `pv-<build id>-init` | as above | One-off container that creates and installs a build's database, then exits |

The rule that holds it together: **only the worker talks to Docker.** The web
app writes jobs to a Postgres table and reads the database and the log files;
the worker does everything else.

## The stack

```text
                     Internet
                        │ HTTPS  previewer.iswe.co.zm, *.previewer.iswe.co.zm
                        ▼
          nginx on the pve01 proxy (CT 100)  ── terminates HTTPS
                        │ HTTP, Host kept, X-Forwarded-Proto: https
                        ▼
 VM 132 ubuntu-previewer ─────────────────────────────────────────────────────────
 │                                                                               │
 │   traefik :80 ──────────────┬──────────────────────────┐                      │
 │      │ reads labels          │ previewer.iswe.co.zm     │ <project>-<branch>.…│
 │      ▼                       ▼                          ▼                      │
 │   socket-proxy (ro)        app :8000 ◄── forward-auth ── pv-412 :8069 (Odoo)   │
 │      │                       │                          pv-413 …              │
 │   docker.sock                │ jobs, reads                ▲  each owns its own │
 │      ▲                       ▼                            │  database        │
 │      │                    postgres :5432 ◄────────────────┘                  │
 │      │                       ▲                                                │
 │      └──── worker ───────────┘ claims jobs; creates and stops pv-* containers │
 │                │                                                              │
 │                └─► /srv/previewer  repos/ builds/ filestore/ logs/ checkouts/ │
 │                                                                               │
 │   ollama :11434 (optional AI) ◄── app asks; worker checks before a build      │
 ─────────────────────────────────────────────────────────────────────────────────
```

### Networks

| Network | Members | Why |
| --- | --- | --- |
| `previewer_net` (control) | traefik, socket-proxy, postgres, app, worker, ollama | Everything the stack itself needs. No preview joins it |
| `previewer_previews` | traefik, postgres, worker, every `pv-*` container | Previews and build containers only. The app and the socket proxy are **not** on it |

The socket proxy can show every container's environment, which includes the
secrets from `.env`. Keeping branch code (which anyone with push access can
change) off the control network means a preview can never reach it or the app.
The worker refuses to start a preview if `previewer_previews` is missing,
rather than fall back to the control network.

### The data folder

`DATA_DIR` (`/srv/previewer` in production) is bind-mounted at the **same
absolute path** in the app, the worker and on the host, so paths the worker
passes to `docker run` resolve on the host.

| Folder | Contents |
| --- | --- |
| `repos/` | Bare Git mirrors: one per project, one per dependency repository, one per Enterprise repository |
| `builds/<id>/` | The exported code of a build (`src/`, `extra/0…`) and its `odoo.conf` |
| `filestore/<id>/` | Odoo's data folder of a build (attachments) |
| `checkouts/` | Shared, read-only Enterprise exports reused by every build of a version |
| `templates/` | Filestores of the ready-made base databases |
| `logs/<id>.log` | Build and runtime log of each build |
| `logs/traefik/access.log` | Traefik's access log (visits) |
| `backups/` | Daily `pg_dump` of the app database |
| `cache/` | Worker's cached stats and access-log offset |
| `worker.heartbeat` | Written by the worker every 10 seconds; read by `/health` and the System page |
| `ollama/` | The AI models Ollama has downloaded, mounted into the `ollama` container at `/root/.ollama` |
| `ai/` | `build-<id>.json`: the saved AI answer of each build that was explained; `pull.json`: progress of the last model download |

## How a request reaches its target

### The dashboard

Traefik's `dashboard` router matches `Host(previewer.iswe.co.zm)` and sends it
to `app`. The dashboard session cookie (`previewer_session`) is **host-only**:
it is never sent to preview hosts.

### A running preview

Each preview container carries Traefik labels: a router `pv-<build id>` for
`Host(<preview host>)`, priority `10000 + build id` (a newer build wins while
old and new briefly share the host during a swap), and the middleware
`previewer-auth@docker`. Traefik only routes to containers Docker reports as
healthy.

```text
browser ──GET https://payroll-feature-x.previewer.iswe.co.zm/web──► nginx ──► traefik
traefik ──GET /auth/forward (X-Forwarded-Host, -Uri, -Proto)──► app
   app: project of this host needs a login?  no ──► 204
                                             yes ─ valid previewer_pass cookie of an active user? ─► 204
                                             else ─► 302 to https://previewer.iswe.co.zm/auth/preview-pass?next=<url>
traefik (on 204) ──► pv-413:8069 ──► Odoo
```

`/auth/preview-pass` on the dashboard sends you through sign-in if needed,
then sets the `previewer_pass` cookie on `.previewer.iswe.co.zm` (signed with
`SECRET_KEY`, 12 hours, HttpOnly) and redirects back. Because Odoo loads
dozens of assets per page, the app caches "does this host need a login" and
"is this user active" for 30 seconds.

### A preview with no running container

The app also has a catch-all router, `HostRegexp(.+)` at priority 1, so any
host without a healthier match lands on the app. A middleware there looks the
host up:

| Host belongs to | Response |
| --- | --- |
| no branch | 404 "No preview at …" |
| a sleeping build | 503 "Waking up…", `Retry-After: 5`; one `wake` job is queued |
| a stale, stopped build | 503 "Sign in and wake it" (or "Waking up…" if you are signed in) |
| anything else (building, failed, stopped) | 503 status page for the branch |

### A friendly link

`/<version>/<project>/<branch>` is the last route of the app: it redirects
(302) to the preview when it runs on that version, to the branch page when it
does not run, and shows a "runs on another version" page when the versions
differ.

## The job queue

There is no Redis or message broker. Jobs are rows in the `jobs` table:

- The app calls `jobs.enqueue()` (and `jobs.queue_build()` for builds, which
  also cancels any build of the same branch still waiting: a newer commit
  supersedes it, and its build row becomes `removed` with "Superseded by a
  newer build").
- The worker claims the oldest runnable job of the types it wants with
  `SELECT … FOR UPDATE SKIP LOCKED`, marks it `running`, and finishes it as
  `done` or `failed` with the error.

Inside the worker:

| Thread | Takes |
| --- | --- |
| `build-0` … `build-N` (N = **Builds at the same time**, default 3) | `build` jobs only. Before claiming, each checks free disk and waits while it is under the pause level |
| `ops` | `sync`, `stop`, `start`, `wake`, `delete`, `pull`, so a stop or sync never waits behind a 20-minute build |
| `scheduler` | The periodic tasks ([Scheduled work](Docs-How-It-Works-Scheduled-Work)) |
| `heartbeat` | Writes `worker.heartbeat` every 10 seconds: Docker reachable, running jobs, disk, per-preview stats, last scheduled runs |

The number of build threads is read when the worker starts, which is why
**Builds at the same time** needs a worker restart. When the worker starts,
jobs left `running` by a previous worker are marked failed ("worker
restarted"), builds left `building` are failed and cleaned up, and log
followers are restarted for running previews.

All job types and payloads: [Jobs and scheduled tasks](Docs-Reference-Jobs).

## Git mirrors

The worker keeps **bare mirrors** under `repos/`: one per project (by project
id), one per dependency repository and one per Enterprise repository (by URL
hash). A build fetches the mirror, checks the commit is there ("Commit …
not found in the repository (force-pushed?)" if not), and exports that exact
commit into `builds/<id>/` with no `.git` folder. Enterprise is exported once
per repository, branch and commit into `checkouts/` and shared read-only by
every build that needs it.

Tokens never appear in a URL, a Git config file, a process list or a log: each
Git call gets an `Authorization` header through Git's `GIT_CONFIG_*`
environment variables, and any error text is redacted before it is shown.
Fetches take a file lock per mirror, so two builds of the same project never
fetch into the same mirror at once.

The app side never runs Git. To list branches, read a branch head, read module
manifests or check that a dependency branch exists, it calls the GitHub REST
API with the same credentials (`previewer/github.py`, `previewer/deps.py`).

## The AI assistant (optional)

In plain words: a small AI model runs in its own container on the same VM.
When someone presses **Explain this failure** on a failed build, the
dashboard sends that build's diagnosis and the end of its log to the model,
and shows the model's answer on the build page. How people use it is in
[Ask the AI assistant](Docs-Using-Failures-And-Tests#ask-the-ai-assistant);
how to switch it on is in
[The System page](Docs-Administration-System#ai-assistant).

The code is `previewer/ai.py`, the `explain` route in
`previewer/web/routes/builds.py`, the **AI assistant** tab in
`previewer/web/routes/admin.py` and `previewer/web/system_view.py`, and one
check in `previewer/worker/main.py`.

![The ollama service on the control network: the app asks it, the worker checks it, previews cannot reach it](images/ai-assistant-architecture.svg)

### Off by default

The setting `ai_enabled` is `0` until someone ticks **Switch on the AI
assistant** and presses **Save**. While it is off, the build page shows no
**AI suggestion** box, the `explain` route answers "The AI assistant is
off", and the worker never asks Ollama anything. The code does not show
whether the live server has it switched on; look at the **On** or **Off**
badge on **System → AI assistant**.

### The `ollama` service in Compose

`docker-compose.yml` declares the service **without a profile**, so every
`docker compose -f docker-compose.yml up -d` starts it, on the server
included. Only the developers' `docker-compose.override.yml` puts it in the
profile `ai`, because the image is large (about 3.4 GB, says the comment
there). Locally it starts only with `docker compose --profile ai up -d`.

```yaml
ollama:
  image: ollama/ollama:0.40.15
  restart: unless-stopped
  mem_limit: ${AI_MEMORY_LIMIT:-3g}
  environment:
    OLLAMA_KEEP_ALIVE: "0"        # unload the model as soon as an answer is done
    OLLAMA_MAX_LOADED_MODELS: "1"
    OLLAMA_NUM_PARALLEL: "1"      # one answer at a time
  volumes:
    - ${DATA_DIR:-/srv/previewer}/ollama:/root/.ollama   # bind mount
  networks: [previewer]
```

| | |
| --- | --- |
| Network | The control network `previewer_net` only. Preview and build containers are on `previewer_previews` and cannot reach it |
| Port | 11434 inside Docker. No port is published on the host |
| Memory | Capped at `AI_MEMORY_LIMIT` (`3g` by default), set in `.env` |
| Models | Stored in `DATA_DIR/ollama`, so they survive a container restart or an update |
| Health check | None. **System → AI assistant** shows whether it is reachable |
| Docker log | json-file, 10 MB × 3, like the other services |

### How the app and the worker talk to it

Plain HTTP to `http://ollama:11434` (the setting `ai_url`, shown as
**Ollama address**). Only these Ollama endpoints are used:

| Who | Call | When | Time limit |
| --- | --- | --- | --- |
| app | `GET /api/version`, `/api/tags`, `/api/ps` | **System → AI assistant** shows the **Status** card: reachable and version, model downloaded and its size, model in memory now | 5 s each |
| app | `POST /api/pull` (streamed) | **Download model**. Runs in a background thread of the app; the progress is written to `DATA_DIR/ai/pull.json` about once a second, and the card refreshes every 3 s | 30 s to connect, 600 s between progress lines |
| app | `POST /api/generate` | **Explain this failure**, and **Try it** on the System tab | 10 s to connect, 240 s for the answer |
| worker | `GET /api/ps` | Before each build thread claims a build, while the assistant is switched on | 2 s |

The app never starts or stops the container: it only calls the HTTP API.

### The model

The default is `qwen2.5-coder:1.5b`, about 1 GB to download (setting
`ai_model`, shown as **Model**). The System tab suggests
`qwen2.5-coder:3b` (about 2 GB) for better answers, with **Memory per build**
of at least `3g`. Any name Ollama knows is accepted if it looks like a model
name (lowercase letters, digits, `.`, `_`, `/`, `-`, an optional `:tag`).
Changing it means pressing **Download model** again.

### What is sent: a sample request

For **Explain this failure** the app reads the last 20,000 bytes of the build
log, builds a prompt and sends one request. For build 412 of the
[worked example](Docs-Using-Worked-Example#4-the-build-runs) it looks like
this (prompt shortened; the parts and their limits are exact):

````json
POST http://ollama:11434/api/generate
{
  "model": "qwen2.5-coder:1.5b",
  "system": "You help developers at ISWE Solutions fix a failed build of custom Odoo modules in the Previewer, which installs a Git branch's modules into a fresh Odoo database. Answer in short Markdown with three headings: \"What went wrong\", \"Where\" and \"How to fix it\".\n\nRules:\n- Use only facts from the build details. Never invent files, fields, methods or modules.\n- The fix belongs in the project's own code. When \"Own code in the traceback\" is given, start from its last line: that is where the project's code was running when it failed.\n- A ValidationError or UserError while loading data means the data, or the code that creates it, breaks one of the module's own rules. Quote the rule from the message and say how to change the data or that code so it meets the rule.\n- Do not suggest checking XML syntax unless the error is an XML syntax error.\n- Do not write example scripts, test code or general checklists. Show a snippet only for the exact change to make, at most 15 lines.\n- If the cause is unclear, say so and name the log line to look at.",
  "prompt": "Project Payroll, branch feature/x, Odoo 19.0 enterprise, commit a1b2c3d.\n\nInstall plan: bank_zm, payroll_zm\n\nThe Previewer's own diagnosis:\n- Invalid view payroll_zm.view_payslip_form_x (hr.payslip) in views/hr_payslip_views.xml:42 (module payroll_zm): Field \"x_bank_ref\" does not exist in model \"hr.payslip\" Hint: The view uses field x_bank_ref, ...\n\nError summary:\n...\n\nEnd of the build log:\n```\n...\n```\n\nExplain the failure and how to fix it.",
  "stream": false,
  "keep_alive": 0,
  "options": {"temperature": 0.2, "num_ctx": 8192, "num_predict": 700}
}
````

| Part of the prompt | Limit |
| --- | --- |
| Project, branch, Odoo version, edition, commit | The commit cut to 7 characters |
| **Install plan** | The repository modules the build planned to install (not the Odoo core or Enterprise modules they pull in), at most 1,500 characters |
| **The Previewer's own diagnosis** | The first 5 findings: title, `file:line`, module, message (600 characters at most) and hint |
| **Error summary** | 1,500 characters at most |
| **Own code in the traceback** | Only when the log has traceback lines in the project's own code (exported under `/mnt/src` or `/mnt/extra/<n>`): the last 6, most recent last, as `module/file.py:line in function`, a line repeated in a row kept once. Found in the whole 20,000-byte tail, not only the part sent below |
| **End of the build log** | The last 7,000 characters |

Build 412 failed on a view, which Odoo's own code reports, so its log has no
traceback line in `/mnt/src` and the prompt above has no **Own code in the
traceback** part. For a failure inside a module's Python code the part comes
just before the log, for example:

```text
Own code in the traceback (most recent last):
- payroll_zm/models/hr_payslip.py:88 in _compute_bank_ref
- bank_zm/models/res_partner_bank.py:41 in _check_account
```

The system text tells the model to start from the last of these lines, since
that is where the project's code was running when it failed. Its other rules:
use only facts from the build details and never invent files, fields, methods
or modules; for a `ValidationError` or `UserError` while loading data, quote
the rule from the message and say how to change the data or the code that
creates it; suggest checking XML syntax only for an XML syntax error; no
example scripts, test code or general checklists, and a snippet only for the
exact change, at most 15 lines; if the cause is unclear, say so and name the
log line to look at. These rules came in with commit `1059200`, after small
models restated the diagnosis and padded answers with checker scripts.

The app keeps only the `response` field of Ollama's answer. An empty answer
is an error ("The model gave an empty answer; try again.").

**Try it** sends the question "In one short sentence, what is Odoo?" with
the system text "You answer in one short sentence." and at most 60 tokens.

### Nothing leaves the server

The build details go only to the `ollama` container on the same VM, over
the control network. No code in the Previewer sends them anywhere else. The
one time Ollama itself reaches the internet is **Download model**, when it
fetches the model from Ollama's online library.

This holds as long as **Ollama address** points at the local service. The
field accepts any `http://` or `https://` host and port, so pointing it at
another Ollama server sends the build details there.

### One question at a time

The app holds a lock around each question. A second question while one is
being answered gets "The assistant is answering another question; try again
in a minute." The app runs as a single Uvicorn process, so the lock holds for
the whole server. Ollama is also set to one model and one answer at a time.

### Memory: it borrows a build slot

The assistant has no memory of its own in the capacity calculation. It uses
the memory set aside for builds, and only while no build runs: the app
refuses to ask while any build is `building`, Ollama unloads the model right
after each answer, and the worker holds new builds while a model is loaded.
The details, with a sequence diagram, are in
[Isolation, memory and naming](Docs-How-It-Works-Isolation-And-Capacity#the-ai-assistant-borrows-a-build-slot).

### The answer on the page

The answer is saved as `DATA_DIR/ai/build-<id>.json` (model, answer, time)
and shown on the build page until someone presses **Ask again**. The model's
text is untrusted: before it is turned from Markdown into HTML, any HTML
outside code blocks and code spans is escaped (`routes/builds._answer_html`),
so an answer can only ever show as text.

## Stack facts at a glance

| | |
| --- | --- |
| Language | Python 3.12 |
| Web | FastAPI 0.115, Uvicorn, Jinja2, HTMX, Tailwind CSS 3 (built in the image), no OpenAPI pages |
| Database | PostgreSQL 16, SQLAlchemy 2, Alembic migrations, psycopg 3 |
| Docker | Docker SDK for Python 7 |
| Secrets | bcrypt password hashes; Fernet (`ENCRYPTION_KEY`) for Git tokens, webhook secrets and URLs, client secrets and the SMTP password |
| Odoo | 18.0, 19.0, 20.0 official images; one Postgres 16 for all |
| AI assistant (optional) | Ollama 0.40.15 with `qwen2.5-coder:1.5b` by default; HTTP calls with httpx; answers rendered with Markdown 3.7 |
