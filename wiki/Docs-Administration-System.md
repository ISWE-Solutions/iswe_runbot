<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# The System page and its settings

**System** (under *Administration* in the sidebar, `/admin/system`) shows the
health of the server and holds the settings that change how the Previewer
behaves: limits, build time limits, sleep and cleanup, alerts, sign-in, mail
and the optional AI assistant.

> [!WARNING]
> **Settings apply to the whole server, for everyone**
>
> There are no roles: every signed-in user can change every setting here,
> and most changes apply within a minute. Check with the team before you
> change limits on the live server. Never press **Send test** (alerts) or
> **Send test email** (mail) on the live server just to check something:
> they send real messages to real people.

## The top of the page

### Disk banner

When the data disk is fuller than **Warn when the disk is this full (%)**, a
red banner shows here and on the Board: "Disk *n*% full (*x* GB free, warning
at *y*%). New builds pause below *z* GB free. Delete old previews or raise the
disk." Below **Pause new builds below this much free disk (GB)**, new builds
wait in the queue instead of failing half-way.

### Status cards

| Card | What it shows |
| --- | --- |
| **Worker** | **Running**, with "heartbeat *n*s ago · Docker ok" (or "Docker unreachable"), or **Not responding** with the reason. The worker builds, starts, stops and cleans up; if it is not responding, nothing happens. It counts as not responding when its last heartbeat is more than 60 seconds old. |
| **Disk (data folder)** | How full the disk holding the previews' data is, as a bar, and "*x* GB free of *y* GB". A **Docker** line below gives the GB used by images (and how much of that is in no container), build cache and volumes, refreshed every 10 minutes. |
| **Server** | The CPU cores and memory Docker can use, and how much memory the running previews use now. |
| **Previews** | "*n* running of *m* allowed", then how many are sleeping, stopped and how many failed builds are kept. When fewer previews fit than the setting allows, it says so: "Setting is 25; only 12 fit in this server's memory". |

The figures come from the worker, which reports every minute. Right after a
restart some show "—" until it has reported.

> [!IMPORTANT]
> **How many previews may run**
>
> The allowed number is **Previews running at once**, capped to what fits:
> the Docker host's memory, minus the memory kept for the system (2 GB by
> default, `RESERVED_MEMORY`), divided among the previews and the builds that
> can run at once, adjusted by **Memory overcommit**. It is also capped so
> the previews' database connections fit in Postgres. When a preview has to
> start and the limit is reached, the preview idle the longest is put to
> sleep. See [Isolation, memory and naming](Docs-How-It-Works-Isolation-And-Capacity).

## The tabs

| Tab | What it is for |
| --- | --- |
| **Previews** | Each running preview: build number (linked), name, memory and CPU now, largest first. Use it to spot a preview using far more memory than the rest. |
| **Build queue** | Jobs waiting for or being run by the worker: builds, and also syncs, starts, stops, wakes, deletes and image pulls, with how long each has waited. "Nothing waiting." is normal. |
| **Scheduled tasks** | The worker's housekeeping tasks, each with its last run and result (✓, or ✗ with a message). A ✗ puts a count on the tab. |
| **Base databases** | The ready-made databases builds copy instead of installing Odoo from scratch, per Odoo version, edition and demo choice, with their status (building, ready or failed; hover a failed one for the error). |
| **Settings** | Limits, builds, and sleep and cleanup. See below. |
| **Alerts** | Where build alerts go: Slack, Microsoft Teams, Discord, Google Chat, a JSON webhook and email. See [Alerts and mail](Docs-Administration-Alerts-And-Mail). |
| **Sign-in** | The Microsoft and GitHub sign-in apps. See [Sign-in with Microsoft and GitHub](Docs-Administration-Sign-In). |
| **Mail** | The SMTP server for email alerts. See [Alerts and mail](Docs-Administration-Alerts-And-Mail#the-mail-server-smtp). |
| **AI assistant** | Switches the optional AI model on or off, downloads it and tries it. See [AI assistant](#ai-assistant) below. |
| **Recent jobs** | Every job, newest first, with type, status, when it was created and any error. Filter with the two lists (**All types**, **All statuses**). A failed `sync` usually means a Git credential cannot read a repository. |

The scheduled tasks and what each one does are explained in
[Scheduled work, sleep and cleanup](Docs-How-It-Works-Scheduled-Work).

## Changing the settings

1. Open **System → Settings**.
2. Change the values. Every field is required. Hover or read the grey help
   under a field for what it does.
3. Press **Save settings**.
4. Read the result:
    - "Settings saved. The worker picks them up on its next check (the number
      of build slots after a worker restart)." Done.
    - The page comes back with red text under one or more fields: nothing was
      saved. Fix those fields and save again.
5. If you changed **Builds at the same time**, ask a server admin to restart
   the worker (see [Health, logs and housekeeping](Docs-Operations-Health-Logs-Housekeeping)).

The page refuses values that do not fit together. In particular, it refuses
limits that would need more memory than the Docker host has: "Only *n* fit:
the Docker host has … GB, and these limits could use … GB including 2g for
the system. Lower the number, the memory per preview or build, or the builds
at once."

### The settings at a glance

The **Settings** tab has three groups. Every setting, with its stored name,
default, accepted values and exactly when it applies, is in
[Runtime settings](Docs-Reference-Settings).

| Group | Settings |
| --- | --- |
| **Limits** | **Previews running at once** · **Builds at the same time** · **Memory per preview** · **CPU cores per preview** · **Memory per build** · **Memory overcommit** |
| **Builds** | **Build time limit (minutes)** · **Start-up check time limit (seconds)** · **Poll GitHub every (minutes)** · **Use ready-made base databases** |
| **Sleep & cleanup** | **Sleep previews idle for (hours)** · **Stop branches with no commits for (days)** · **Delete stale branches after (days)** · **Keep deleted branches for (hours)** · **Keep failed build logs for (days)** · **Prune unused build images every (days)** · **Keep app database backups for (days)** · **Warn when the disk is this full (%)** · **Pause new builds below this much free disk (GB)** |

The settings on the **Alerts**, **Sign-in**, **Mail** and **AI assistant**
tabs are stored the same way and are in the same reference.

### Which setting for which problem

| Problem | Look at |
| --- | --- |
| Previews are put to sleep while people use them | **Previews running at once** (and the cap on the **Previews** card), then **Memory per preview** and **Memory overcommit**. |
| Previews fall asleep too soon, or stay up all night | **Sleep previews idle for (hours)**; 0 turns sleeping off. |
| Builds are slow to start when many branches change | **Builds at the same time** (needs a worker restart; each build needs memory). |
| Enterprise builds with demo data fail with memory errors | **Memory per build**. |
| Large modules fail with a timeout | **Build time limit (minutes)**, or **Start-up check time limit (seconds)** if the build installs but the preview never answers. |
| A strange failure you want to rule out | Untick **Use ready-made base databases** for a build or two, then tick it again. |
| The disk fills up | **Keep failed build logs for (days)**, **Delete stale branches after (days)**, **Prune unused build images every (days)**, **Keep app database backups for (days)**. |
| New commits are noticed late (no webhook) | **Poll GitHub every (minutes)**. Do not set it to 0 (see the warning in [Runtime settings](Docs-Reference-Settings#builds)). |

## AI assistant

The **AI assistant** tab switches on a small AI model that runs on the
Previewer's own server and explains failed builds. It is **off** until
someone switches it on. When it is on, failed builds show **Explain this
failure** at the bottom of their **Why it failed** tab
([Ask the AI assistant](Docs-Using-Failures-And-Tests#ask-the-ai-assistant)).
Nothing leaves the server: the model runs in the `ollama` container next to
the Previewer.

The tab has two cards: **AI assistant** (the settings) and **Status**.

### Switching it on

1. Open **System → AI assistant**. The badge next to the card title says
   **On** or **Off**.
2. Tick **Switch on the AI assistant** and press **Save**. The message reads
   "AI assistant saved and switched on: failed builds show Explain this
   failure."
3. On the **Status** card, check that **Ollama** says **Reachable**.
4. If the model says **not downloaded**, press **Download model**. It is
   about 1 GB. A progress bar shows how far it is ("Downloading
   qwen2.5-coder:1.5b: 40% of 0.99 GB. You can leave this page."), and the
   card refreshes itself every 3 seconds.
5. Press **Try it**. The model answers one short question, for example
   "✓ The model answered: …". The model is loaded from disk for every
   answer and freed afterwards, so expect a short wait each time.

To switch it off, untick **Switch on the AI assistant** and press **Save**
("AI assistant saved; it is off."). The button disappears from build pages.
The downloaded model stays on disk for next time.

### The settings card

| Field | What it does |
| --- | --- |
| **Switch on the AI assistant** | Shows **Explain this failure** on failed builds. Off by default |
| **Model** | The Ollama model to use. `qwen2.5-coder:1.5b` (about 1 GB) is the default and suits the server. `qwen2.5-coder:3b` (about 2 GB) answers better but is slower and needs **Memory per build** of at least `3g`. After a change, press **Download model** again. Refused unless it looks like an Ollama model name ("An Ollama model name, like qwen2.5-coder:1.5b") |
| **Ollama address** | Where the model server listens: `http://ollama:11434`, the `ollama` service of this server. Scheme, host and port only ("Like http://ollama:11434 (scheme, host and port only)"). Change it only to use another Ollama server, and remember that build details are then sent there |

A grey note under the fields explains the memory: "The assistant takes no
memory from previews: it borrows the memory set aside for a build. It answers
only when no build is running, frees the model right after each answer, and
a new build waits for an answer in progress (about a minute)." How that works:
[The AI assistant borrows a build slot](Docs-How-It-Works-Isolation-And-Capacity#the-ai-assistant-borrows-a-build-slot).

### The status card

| Line | Shows |
| --- | --- |
| **Ollama** | **Reachable** with Ollama's version, or **Not reachable** with the reason, for example "Cannot reach Ollama at http://ollama:11434 (ConnectError)" |
| **Model** | The model name, then **downloaded** with its size in GB, **downloading…**, or **not downloaded** |
| **In memory now** | The GB the model holds while it answers ("answering now; freed when it is done"), or "no (it loads for each answer)" |

Below the lines:

- a progress bar while a download runs, or "The last download failed: …"
  with Ollama's reason;
- **Download model**, only when Ollama is reachable, the model is not
  downloaded and no download runs;
- **Try it**, only when the model is downloaded. Like **Explain this
  failure**, it refuses while a build is running.

> [!NOTE]
> **Not reachable**
>
> **Not reachable** means the `ollama` container is not running or the
> address is wrong. On the server it starts with the rest of the stack; on a
> developer's machine it starts only with `docker compose --profile ai up -d`
> ([Running it locally](Docs-Development-Local)). **Download model** stays
> hidden until Ollama is reachable.

## Where the values come from

The settings live in the `settings` table of the Previewer's own database.

- A setting nobody has saved yet uses its default. For a few limits the
  default comes from the server's `.env` file (for example
  `MAX_RUNNING_PREVIEWS`); for the rest it is built into the code.
- Once **Save settings** has been pressed, every value on the **Settings**
  tab is stored in the database and `.env` no longer matters for those.
- On the **Sign-in** tab a blank field still means "use the server's `.env`
  value" (marked "· from server .env").

The daily backup of the Previewer's database includes these settings. Secrets
in them (webhook URLs, client secrets, the SMTP password) are encrypted with
the server's `ENCRYPTION_KEY`; see [Backup and restore](Docs-Operations-Backup-And-Restore).
