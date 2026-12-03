<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Jobs and scheduled tasks

The web app never does slow or Docker work itself: it writes a row to the
`jobs` table and the worker picks it up. The worker also runs periodic tasks
on its own scheduler thread. This page lists every job type, the states of
jobs and builds, and every scheduled task with its interval. The design is
explained in [Architecture](Docs-How-It-Works-Architecture#the-job-queue),
and what the periodic tasks are for in
[Scheduled work, sleep and cleanup](Docs-How-It-Works-Scheduled-Work).

## The queue

| Step | Code | What happens |
| --- | --- | --- |
| Enqueue | `jobs.enqueue(s, type, payload, branch_id=, build_id=)` | Inserts a `queued` row. Builds always go through `jobs.queue_build(s, branch)`, which first cancels the branch's builds still waiting and creates the `builds` row |
| Claim | `jobs.claim(s, types)` | Takes the oldest (lowest id) `queued` job of the given types whose `run_after` has passed, with `SELECT … FOR UPDATE SKIP LOCKED`; sets it `running`, adds 1 to `attempts`, sets `started_at` |
| Run | `Worker.handle(job)` in `worker/main.py` | Calls the code for the type |
| Finish | `jobs.finish(s, job, error)` | `done`, or `failed` with `error` = `<exception type>: <message>` |

A job is tried once. There are no automatic retries: a failed job stays
failed, and someone presses the button again (or the next poll queues a new
`sync`).

### Who takes what

| Worker thread | Job types | Waits between empty polls |
| --- | --- | --- |
| `build-0` … `build-N` (N = **Builds at the same time**, read when the worker starts) | `build` | 2 s; 30 s while free disk is below the pause level |
| `ops` | `sync`, `stop`, `start`, `wake`, `delete`, `pull` | 2 s |

So a stop, a wake or a sync never waits behind a 20-minute build, but two
`ops` jobs run one after the other.

## Job types

| Type | Payload | Queued by | The worker |
| --- | --- | --- | --- |
| `build` | `{build_id}` | `jobs.queue_build`: selecting a branch, **Rebuild**, **Pull latest & rebuild**, **Build anyway**, a version or settings change, a slug change, `sync` finding a new commit | Runs the [build pipeline](Docs-How-It-Works-Build-Pipeline) for that build |
| `sync` | `{project_id}`, optionally `rebuild: true` | A new project or combined preview, **Sync branches now** on a project, **Refresh parts** on a combined preview, the GitHub webhook, the `poll` task, **Pull latest & rebuild** on a combined preview (`rebuild: true`) | Lists the repository's branches on GitHub, records new heads, marks branches gone from GitHub as deleted, and queues builds of selected branches that need one. For a combined or Try Odoo preview, reads its parts' heads instead; `rebuild` builds it even if no part moved |
| `stop` | `{build_id}` | **Stop** on a branch, the `cleanup_stale` task | Stops the preview container; the build becomes `stopped` |
| `start` | `{build_id}` | **Wake** on a branch whose preview is stopped | Starts the container (making room under the running limit first) and waits for the start-up check; the build becomes `running` |
| `wake` | `{build_id}` | A visit to a sleeping (or stale, stopped) preview's host, at most one waiting per build; **Wake** on a branch whose preview is sleeping | Same as `start` |
| `delete` | `{build_id, container_id, db_name, purge_log?}` | Deleting a build, a branch's builds, a project or combined preview; the `cleanup_deleted` and `cleanup_stale` tasks | Removes the container, database, role, code and filestore; with `purge_log` also the log. The payload is a snapshot because the build row is usually already deleted |
| `pull` | `{version}` | **Pull image** on **Odoo versions** | `docker pull` of that version's image |

`sync` is queued at most once per project at a time: the webhook, the poll
and **Refresh parts** check for a waiting one first. A webhook or poll does not
build a branch whose auto-rebuild is paused; a new selected branch builds
once; after that, only a new commit rebuilds it.

## Job states

```text
               claim                       finish
  queued ──────────────────► running ──────────────► done
    │                          │
    │                          ├── an exception ───► failed  (error saved)
    │                          │
    │                          └── worker restarts ► failed  ("worker restarted")
    │
    └── superseded / deleted ──────────────────────► cancelled
```

| From | To | When |
| --- | --- | --- |
| `queued` | `running` | A worker thread claims it |
| `running` | `done` | The job finished without an exception |
| `running` | `failed` | The job raised; or the worker started and found it still `running` from a previous worker |
| `queued` | `cancelled` | A newer build of the same branch was queued (the old build becomes `removed`, "Superseded by a newer build"); the build was deleted; the project or branch was deleted or cleaned up |

Finished jobs (`done`, `failed`, `cancelled`) are deleted after 30 days by
`cleanup_jobs`. **System > Recent jobs** lists them, filtered by type and
status; `/health` reports the count per status.

## Build statuses

A build's `status` changes through jobs and tasks:

| From | To | Caused by |
| --- | --- | --- |
| (new) | `queued` | `jobs.queue_build` |
| `queued` | `building` | A build thread claims its `build` job |
| `queued` | `removed` | A newer build of the branch was queued before it started |
| `building` | `running` | The pipeline's health check passed (step 7, the swap) |
| `building` | `failed` | Any pipeline step failed; or the worker restarted during the build |
| `running` | `sleeping` | `sleep_idle` (no visits for **Sleep previews idle for (hours)**), or the running limit when another preview needs room |
| `sleeping`, `stopped` | `running` | A `wake` or `start` job |
| `running`, `sleeping` | `stopped` | A `stop` job |
| `running`, `sleeping`, `stopped` | `removed` | A newer build of the branch went live (swap), or a `delete` job |

A deleted build's row is removed at once by the dashboard; the `delete` job
cleans up after it.

## Scheduled tasks

The scheduler thread wakes every **15 seconds**, walks the task list in the
order below, and runs each task that is due: one at a time, never in a build
slot. A task is due when its interval has passed since `last_run_at` in
`scheduler_state`, so intervals survive worker restarts. Intervals that come
from settings are read at every tick, so a change on **System > Settings**
applies without a restart. A task that raises is recorded as failed with its
error; the others carry on. **System > Scheduled tasks** shows each task's
last run, result and message.

| Task | Module | Every | Does |
| --- | --- | --- | --- |
| `poll` | `automation.py` | **Poll GitHub every (minutes)** (5; at least 1) | Queues a `sync` for every project that has none waiting or running: the fallback for missed webhooks |
| `visits` | `automation.py` | 30 s | Reads new lines of Traefik's access log, sets each visited preview's `last_accessed_at` (at most once a minute per build); empties the log once it passes 50 MB |
| `disk_guard` | `automation.py` | 30 s | When free disk is below **Pause new builds below this much free disk (GB)** (5), pushes every runnable queued build's `run_after` 5 minutes ahead and writes "Waiting for disk space" in its log |
| `sleep_idle` | `automation.py` | 1 min | Puts running previews with no visit for **Sleep previews idle for (hours)** (3; 0 = never) to sleep, then sleeps the longest-idle ones until the running limit holds |
| `stats` | `automation.py` | 1 min | Collects Docker and per-preview memory and CPU use into `DATA_DIR/cache/stats.json` for the System page |
| `cleanup_deleted` | `maintenance.py` | 1 h | Removes branches deleted on GitHub longer ago than the grace period (24 h), with all their builds (skips a branch while it builds) |
| `cleanup_stale` | `maintenance.py` | 1 day | Stops selected branches with no new commit and no visit for 30 days (starred branches never) and marks them stale; later deletes their builds and unselects them once the last commit is older than 60 days and nobody visited. A visit, a new commit or a wake clears the mark |
| `cleanup_builds` | `maintenance.py` | 1 h | Tears down leftovers of replaced builds; deletes failed and replaced build rows and their logs older than 14 days, keeping each branch's latest failure |
| `cleanup_jobs` | `maintenance.py` | 1 day | Deletes finished jobs older than 30 days |
| `prune_enterprise` | `maintenance.py` | 1 day | Deletes Enterprise checkouts no container uses (keeping the newest per repository and branch), build folders, filestores and logs with no build row, and orphaned preview containers |
| `prune_images` | `maintenance.py` | **Prune unused build images every (days)** (7; at least 1) | Removes `previewer-odoo:*` images no container uses, and old untagged copies of the app image (label `previewer.app`). Other images are never touched |
| `backup` | `maintenance.py` | 1 day | `pg_dump` of the app database inside the `postgres` container, gzipped to `DATA_DIR/backups/previewer-YYYY-MM-DD.sql.gz`; deletes dumps older than 14 days |
| `prune_db_templates` | `templates.py` | 6 h | Drops base databases unused for 7 days or made more than 14 days ago, failed ones, any beyond the 2 most recently used per version, edition and demo choice, and template folders no row knows about |

The numbers in brackets are the defaults. The retention periods (24 h,
30 and 60 days, 14 days) and the backup age are System settings too; all are
listed in [Runtime settings](Docs-Reference-Settings). The 30-day job history, the 50 MB
access-log limit and the template ages are fixed in code.

## Other loops in the worker

| Loop | Interval | Does |
| --- | --- | --- |
| `heartbeat` thread | 10 s | Writes `DATA_DIR/worker.heartbeat`: time, Docker reachable, running job ids, disk, the cached stats and the last run of each task. `/health` calls the worker unhealthy when it is older than 60 s |
| Start-up recovery | once | Jobs left `running` become `failed` ("worker restarted"); builds left `building` become `failed` and are torn down (log kept); log followers restart for running previews; `hardening.secure_legacy()` upgrades older previews |

## Looking at the queue

On the dashboard: **System > Build queue** (every queued and running job),
**System > Recent jobs** (filter by type and status) and
**System > Scheduled tasks**. From the server:

```bash
curl -s http://preview.localhost/health        # "queue": {"done": …, "queued": …, …}
docker compose exec postgres psql -U previewer previewer -c \
  "SELECT type, status, count(*) FROM jobs GROUP BY 1, 2 ORDER BY 1, 2"
docker compose exec postgres psql -U previewer previewer -c \
  "SELECT id, type, payload, error FROM jobs WHERE status = 'failed' ORDER BY id DESC LIMIT 10"
docker compose logs -f worker                   # "[build-0] job 812 build {'build_id': 412}"
```

Use the production address instead of `preview.localhost` on the server.
