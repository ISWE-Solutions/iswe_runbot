---
title: System
covers: /admin/system, /admin/system?tab=previews, /admin/system?tab=queue, /admin/system?tab=tasks, /admin/system?tab=templates, /admin/system?tab=settings, /admin/system?tab=alerts, /admin/system?tab=sign-in, /admin/system?tab=mail, /admin/system?tab=ai, /admin/system?tab=jobs
---
The **System** page shows the health of the server and lets you tune how the Previewer behaves: limits, sleep and cleanup, alerts, sign-in and mail. Every signed-in user can change these settings, and most changes apply at once, so check with the team before changing limits.

## Status cards

Four cards at the top give a quick view of the server.

| Card | What it shows |
| --- | --- |
| **Worker** | **Running** with the age of its last heartbeat and whether Docker is reachable, or **Not responding**. The worker is the background process that builds, starts, stops and cleans up. If it is not responding, nothing gets built: see [Running the server](#when-something-breaks). |
| **Disk (data folder)** | How full the disk holding the previews' data is, and how many GB are free. Below it, a **Docker** line shows the GB used by images (and how much of that no container uses), build cache and volumes, refreshed every 10 minutes. |
| **Server** | The CPU cores and memory Docker can use, and how much memory the previews use right now. |
| **Previews** | How many previews are running of how many are allowed, and how many are sleeping, stopped, and how many failed builds are kept. |

### The running limit

Only a limited number of previews can run at once, because each one holds memory. The limit is the **Previews running at once** setting, but capped to what really fits in the server's memory (memory per preview, builds at the same time, the memory kept for the system, and the overcommit setting). When the cap is lower than the setting, the **Previews** card says so, for example "Setting is 25; only 12 fit in this server's memory".

When a preview needs to start and the limit is reached, the preview idle the longest is put to sleep. A visit wakes it again.

### Disk warning

When the disk is fuller than **Warn when the disk is this full (%)**, a red banner shows here and on the Board. Below **Pause new builds below this much free disk (GB)**, new builds wait in the queue instead of failing half-way. Free space by deleting old previews or failed builds, or ask whoever looks after the server for a bigger disk.

## Previews

Each running preview with its build number (linked to the build page), its name, and the memory and CPU it uses right now. The worker reports these figures every minute; an empty list right after a restart just means it has not reported yet. Use it to spot a preview that uses far more memory than the others.

## Build queue

The jobs waiting for the worker: builds, but also syncs (listing branches), starts, stops, wakes, deletes and image pulls. Each shows its number, type (linked to the build where there is one), status and how long it has waited. "Nothing waiting." is the normal state.

If jobs wait for a long time, check the **Worker** card, the disk warning, and **Builds at the same time**.

## Scheduled tasks

The worker runs housekeeping on its own. Each task shows when it last ran and its result (✓ or ✗ with a message). A ✗ puts a count on the tab.

| Task | How often | What it does |
| --- | --- | --- |
| `poll` | Every **Poll GitHub every (minutes)** | Lists every project's branches on GitHub and records new commits: the safety net for missed webhooks. |
| `visits` | 30 seconds | Records when each preview was last visited. |
| `sleep_idle` | 1 minute | Puts idle previews to sleep and keeps the running limit. |
| `disk_guard` | 30 seconds | Holds new builds while free disk is low. |
| `stats` | 1 minute | Measures memory and CPU per preview. |
| `cleanup_deleted` | Hourly | Removes branches deleted on GitHub after the grace period. |
| `cleanup_stale` | Daily | Stops stale branches and later deletes their builds. Starred branches are never stale. |
| `cleanup_builds` | Hourly | Removes leftovers of replaced builds and old failed builds with their logs. |
| `cleanup_jobs` | Daily | Deletes finished jobs older than 30 days. Polling GitHub adds hundreds of small jobs a day, so without this the jobs list and the nightly backup keep growing. |
| `prune_enterprise` | Daily | Removes unused Enterprise copies and leftover files. |
| `prune_images` | Every **Prune unused build images every (days)** | Removes Docker images this system built that nothing uses, including the old untagged copies of the Previewer's own image that each update leaves behind. |
| `prune_db_templates` | Every 6 hours | Removes base databases not used for a while. |
| `backup` | Daily | Saves a backup of the Previewer's own database. |

## Base databases

Installing Odoo and Enterprise from scratch takes minutes. So the first build of each Odoo version, edition and demo choice prepares a ready-made base database, and later builds copy it and install only the project's modules. That makes builds much faster.

The table lists each base database: **Odoo** version, **Edition**, **Demo**, **Status** (building, ready or failed; hover a failed one for the error), **Last used** and its key. "None yet" means no build has needed one. They are rebuilt when they get old and pruned when unused. You can turn the feature off with **Use ready-made base databases** under Settings, for example to rule it out while chasing a strange build failure.

## Settings

Change the values and press **Save settings**. They apply on the worker's next check; **Builds at the same time** applies after the worker restarts. Every field is required. If the limits would not fit in the server's memory, the page refuses them and explains how many previews fit.

### Limits

| Setting | What it does |
| --- | --- |
| **Previews running at once** | The most previews that run together. When exceeded, the longest-idle preview is put to sleep. Capped to what fits in the Docker host's memory. Default 25. |
| **Builds at the same time** | How many builds run in parallel. More is faster when many branches change, but each build needs memory. Applies after the worker restarts. Default 3. |
| **Memory per preview** | The memory limit of each preview, for example `1536m` or `2g`. Default `1536m`. |
| **CPU cores per preview** | The CPU share of each preview, for example `1` or `0.5`. Default 1. |
| **Memory per build** | The memory limit while installing. Installing Enterprise with demo data needs more. Default `2g`. |
| **Memory overcommit** | Between 1 and 4. 1 means previews and builds may never use more than the host has. 2 bets they stay at half their limit: more previews fit, but a busy host may kill containers. Default 1. |

### Builds

| Setting | What it does |
| --- | --- |
| **Build time limit (minutes)** | A build that takes longer is stopped and marked failed (diagnosed as a timeout). Default 20. |
| **Start-up check time limit (seconds)** | How long a new preview may take to answer before the build fails. Default 120. |
| **Poll GitHub every (minutes)** | How often the worker checks GitHub for new commits, as a fallback for webhooks. 0 turns polling off. Default 5. |
| **Use ready-made base databases** | Builds copy a prepared database instead of installing Odoo from scratch (see Base databases). On by default. |

### Sleep & cleanup

| Setting | What it does |
| --- | --- |
| **Sleep previews idle for (hours)** | A running preview with no visits for this long goes to sleep. 0 turns sleeping off. Default 3. |
| **Stop branches with no commits for (days)** | A branch with no new commits and no visits for this long is stopped as stale. Default 30. |
| **Delete stale branches after (days)** | A stale branch still untouched after this long has its builds deleted and is unselected. Default 60. |
| **Keep deleted branches for (hours)** | How long the preview of a branch deleted on GitHub is kept before everything is removed. Default 24. |
| **Keep failed build logs for (days)** | Failed builds and their logs older than this are removed. Default 14. |
| **Prune unused build images every (days)** | How often unused Docker images built by the Previewer are removed. Default 7. |
| **Keep app database backups for (days)** | How many days of daily backups are kept. Default 14. |
| **Warn when the disk is this full (%)** | Shows the disk warning banner above this level (1 to 100). Default 80. |
| **Pause new builds below this much free disk (GB)** | New builds wait while free disk is below this. Default 5. |

## Alerts

Alerts tell the team about builds without anyone watching the Board. Every channel you set up gets every alert. A save applies at once, with no restart.

### Which events send an alert

- A build fails.
- A failed branch is fixed: its next build runs again.
- Module tests start failing on a branch.
- Module tests pass again after failing.

Each alert names the project, branch and build, with a link to it. A successful build of a branch that was already fine sends nothing, so alerts stay rare and worth reading.

### Channels

Each channel has a card. Paste the URL and press **Save**; the card then shows **On** and "Saved (encrypted)". URLs are stored encrypted and never shown again; leave the field blank to keep the saved URL. To stop a channel, tick **Turn off and remove the saved URL** and press **Save**.

| Channel | Where to get the URL |
| --- | --- |
| **Slack** | Slack → Apps → Incoming Webhooks → Add to a channel; copy the Webhook URL (`https://hooks.slack.com/…`). |
| **Microsoft Teams** | In the channel: ⋯ → Workflows → "Post to a channel when a webhook request is received"; copy the URL it shows at the end. |
| **Discord** | Channel settings → Integrations → Webhooks → New Webhook → Copy Webhook URL (`https://discord.com/api/webhooks/…`). |
| **Google Chat** | In the space: Apps & integrations → Webhooks → Add webhook; copy its URL (`https://chat.googleapis.com/…`). |
| **Other (JSON webhook)** | Any service that accepts a JSON POST, such as Mattermost, Rocket.Chat, n8n, Zapier or your own. It receives the fields event, title, detail, url, project, branch and build_id. |

### Email

The **Email** card sends alerts by email. Enter the addresses in **Send alerts to**, separated by commas, and press **Save**. Blank turns email alerts off. Email needs the mail server set up on the **Mail** tab; until then the card says what is missing, with a link.

### Send test

Once a channel is saved, **Send test** sends a test alert to that channel only and shows whether it arrived or the error (for example "The webhook answered 404"). A broken channel never stops the others from getting their alerts.

## Sign-in (sign in with Microsoft and GitHub)

The **Sign-in** tab lets people sign in with their Microsoft or GitHub account instead of a password. Each provider has a card showing **Ready** or **Not set up** (with "Still needed: ..."), the address to register with the provider, and the fields. A save applies at once, with no restart.

A blank field uses the value from the server's `.env` file, marked "· from server .env" (or "· default"). Client secrets are stored encrypted and never shown again; leave the secret blank to keep the current one, or tick **Remove the saved secret** to clear it.

### Microsoft

Anyone in the company's Microsoft Entra tenant can sign in.

1. In the Entra admin center, go to App registrations → New registration.
2. Supported account types: this organisational directory only (single tenant).
3. Redirect URI: platform Web, the **Redirect URI** shown on the card. On the live server it is `https://previewer.iswe.co.zm/auth/microsoft/callback`. Copy it exactly; Microsoft refuses any other address.
4. Certificates & secrets → New client secret. Copy its Value (not its ID).
5. On the card, fill in **Tenant ID** (the Directory (tenant) ID, a GUID, not a domain), **Client ID** (the Application (client) ID, a GUID) and **Client secret** (the secret's Value). Both IDs are on the app registration's Overview page.
6. Press **Save Microsoft**.

The default delegated permissions (`openid`, `email`, `profile`) are enough. Client secrets expire; when sign-in stops working, create a new secret and save it here.

### GitHub

Only active members of the organisation on the card can sign in, with their primary verified email address.

1. On GitHub, open the organisation → Settings → Developer settings → OAuth Apps → New OAuth App.
2. Homepage URL: `https://previewer.iswe.co.zm`. Authorization callback URL: the **Authorization callback URL** shown on the card, `https://previewer.iswe.co.zm/auth/github/callback` on the live server.
3. Register the app, then Generate a new client secret.
4. On the card, fill in **Client ID**, **Client secret** and **Organisation** (blank uses the server value, by default `ISWE-Solutions`).
5. Press **Save GitHub**.

This OAuth app is only for signing in. It has nothing to do with the Git credentials used to pull code.

## Mail

The **Mail** tab sets the mail server (SMTP) the Previewer sends email alerts through. The card shows **Set up** or **Not set up** with "Still needed: ...". A save applies at once, with no restart.

| Field | What to enter |
| --- | --- |
| **SMTP server** | The host name only, for example `smtp.office365.com` (Microsoft 365) or `smtp.gmail.com` (Gmail / Google Workspace). No `https://`, no port. |
| **Port** | 587 with STARTTLS, 465 with SSL/TLS, 25 for an internal relay. |
| **Security** | **STARTTLS (usually port 587)**, **SSL/TLS (usually port 465)** or **None (internal relay, usually port 25)**. |
| **Username** | Usually the full mailbox address. Blank for a relay that needs no login. |
| **Password** | The mailbox password, or an app password when the mailbox uses multi-factor sign-in. Stored encrypted and never shown again; blank keeps the saved one. Tick **Remove the saved password** to clear it. |
| **From address** | Who alerts come from, for example `Previewer <previewer@iswe.co.zm>`. The account above must be allowed to send as it. |

Press **Save mail settings**.

### Microsoft 365 notes

1. Server `smtp.office365.com`, port 587, STARTTLS.
2. Username and From: the mailbox address, for example `previewer@iswe.co.zm`.
3. In the Microsoft 365 admin center → Users → the mailbox → Mail → Manage email apps, tick **Authenticated SMTP**.
4. If sign-in is refused because security defaults are on, ask the Microsoft 365 admin for an app password or an SMTP relay.

### Send test email

Under **Send a test email**, enter an address in **Send to** and press **Send test email**. It sends one message with the saved settings, so save first. The result shows below: success, or a plain explanation of what went wrong (wrong password, server unreachable and so on).

## AI assistant

The **AI assistant** tab switches on a small AI model that runs on the Previewer's own server and explains failed builds. Nothing leaves the server: the model reads the build's diagnosis and the end of its log, and answers on the build page.

1. Tick **Switch on the AI assistant** and press **Save**. Failed builds now show **Explain this failure** at the bottom of their **Why it failed** tab ([Explain this failure](#explain-this-failure)).
2. Under **Status**, **Ollama** should say **Reachable** (Ollama is the program that runs the model). If the model is **not downloaded**, press **Download model**: about 1 GB, a few minutes. A progress bar shows how far it is, and you can leave the page.
3. Press **Try it**: the model answers a one-line question. The first answer after a while takes longer, because the model has to load.

| Field | What it does |
| --- | --- |
| **Model** | Which model to use. `qwen2.5-coder:1.5b` (about 1 GB) suits this server. `qwen2.5-coder:3b` (about 2 GB) gives better answers but needs more memory and is slower. After changing it, press **Download model** again. |
| **Memory to keep free for the model** | While the assistant is on, this much memory is set aside when the Previewer works out how many previews can run at once, so loading the model never squeezes previews. The tab shows how many previews fit with the assistant off and on. Use 1536m for a 1.5b model, 2560m for a 3b one. |
| **Ollama address** | Where the model server listens: `http://ollama:11434`, the `ollama` service next to the Previewer. Change it only to use another Ollama server. |

How it behaves:

- The model is loaded when someone asks a question and freed after five idle minutes; **In memory now** shows whether it is loaded.
- One question at a time. A second person asking at the same moment is told to try again in a minute.
- An answer takes about 30–60 seconds on this server.
- Answers are suggestions from a small model and can be wrong. The build page says so under each answer.

To switch the assistant off, untick **Switch on the AI assistant** and **Save**: the button disappears and the memory goes back to previews. The downloaded model stays on disk for next time.

## Recent jobs

Every job the worker has run recently, newest first: its number, type (build, start, stop, wake, delete, sync or pull), status (queued, running, done, failed or cancelled), when it was created and any error. Filter by type and status with the two lists. A failed `sync` job usually means a Git credential cannot read a repository; the error says which.
