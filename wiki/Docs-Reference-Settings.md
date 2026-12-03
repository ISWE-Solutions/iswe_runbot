<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Runtime settings

Runtime settings are the values people change while the Previewer runs, on the
**System** page. They are stored in the `settings` table of the Previewer's
own database (one row per setting: `key`, `value`, both text) and read by the
app and the worker when they need them, so a change needs no redeploy.

The settings that only change when the server is set up (domain, database,
secrets, data folder) are environment variables in `.env`, listed in
[Environment variables](Docs-Reference-Environment). How to use the System page is in
[The System page and its settings](Docs-Administration-System).

## How a value is found

1. If the `settings` table has a row for the key, that value is used.
2. Otherwise the default is used. For some keys the default comes from the
   server's `.env` (the **Default** column names the variable); for the rest it
   is built into the code (`previewer/appsettings.py`).

Pressing **Save settings** on **System → Settings** writes a row for every
setting on that tab at once, so after the first save `.env` no longer affects
those. The sign-in values behave differently: a blank or `.env`-equal value
deletes the row, so `.env` applies again (see [Sign-in](#sign-in)).

Values ending in `_enc` are encrypted with the server's `ENCRYPTION_KEY`
(Fernet). They are never shown on screen or written to logs. If
`ENCRYPTION_KEY` changes, they can no longer be read and must be saved again.

## When a change takes effect

| Where it is used | When the change applies |
| --- | --- |
| Scheduled tasks (sleep, polling, cleanup, backups, disk checks) | At the task's next run: the scheduler reads the values every 15 seconds. |
| Build settings (memory, CPU, time limits, base databases) | For builds that start after the save. Running and sleeping previews keep the memory and CPU limits they were built with until they are rebuilt. |
| **Builds at the same time** | Only after the worker restarts. |
| Alerts, sign-in and mail | At once, on the next alert, sign-in or email. |
| AI assistant | At once: the next build page, question or worker check reads them. |

## Limits

Edited on **System → Settings**, group **Limits**.

| Key | On screen | Default | Accepted values | Effect |
| --- | --- | --- | --- | --- |
| `max_running_previews` | **Previews running at once** | 25 (`MAX_RUNNING_PREVIEWS`) | Whole number, at least 1 | The most previews running together. When a preview must start and the limit is reached, the longest-idle preview is put to sleep. Applied whenever a preview starts or wakes, and every minute by the sleep task while sleeping is on. The limit really applied is capped to what fits in the Docker host's memory and in Postgres' connections; the **Previews** card shows both. Save is refused when the number does not fit in memory. |
| `max_concurrent_builds` | **Builds at the same time** | 3 (`MAX_CONCURRENT_BUILDS`) | Whole number, at least 1 | How many builds run in parallel (the worker's build slots). Each running build counts against memory with **Memory per build**. Applies after a worker restart. |
| `preview_memory_limit` | **Memory per preview** | `1536m` (`PREVIEW_MEMORY_LIMIT`) | A size like `1536m` or `2g`, at least `256m` | The memory limit of each preview container. A preview that exceeds it is killed by Docker. Used at once in the capacity calculation; applies to containers built after the change. |
| `preview_cpus` | **CPU cores per preview** | 1.0 (`PREVIEW_CPUS`) | A number above 0, for example `1` or `0.5` | The CPU share of each preview container. Applies to previews built after the change. |
| `build_memory_limit` | **Memory per build** | `2g` (`BUILD_MEMORY_LIMIT`) | A size, at least `256m` | The memory limit of the container that installs the modules. Installing Enterprise with demo data needs more. |
| `memory_overcommit` | **Memory overcommit** | 1 | A number from 1 to 4 | 1: previews and builds may never be promised more memory than the host has. 2: assumes they use half their limit, so twice as many fit, but a busy host may kill containers. |

## Builds

Edited on **System → Settings**, group **Builds**.

| Key | On screen | Default | Accepted values | Effect |
| --- | --- | --- | --- | --- |
| `build_timeout_minutes` | **Build time limit (minutes)** | 20 (`BUILD_TIMEOUT_MINUTES`) | Whole number | A build that takes longer is stopped and marked failed, diagnosed as a timeout. |
| `health_timeout_seconds` | **Start-up check time limit (seconds)** | 120 (`HEALTH_TIMEOUT_SECONDS`) | Whole number | How long a new preview may take to answer before the build fails. Also how long a sleeping preview may take to wake before it is stopped again. |
| `poll_minutes` | **Poll GitHub every (minutes)** | 5 | Whole number | How often the worker's `poll` task queues a `sync` of every project, the safety net for missed GitHub webhooks. |
| `use_db_templates` | **Use ready-made base databases** | on (`1`) | Tick box: stored as `1` or `0` | Builds copy a prepared base database per Odoo version, edition and demo choice instead of installing Odoo (and Enterprise) from scratch. Untick to rule it out while chasing a strange failure. |

> [!WARNING]
> **`poll_minutes` = 0 does not turn polling off**
>
> The help text says "0 turns polling off", but the code at `origin/odoo`
> runs the `poll` task at least once a minute: `0` makes it poll **every
> minute**, the most often possible. Keep a value of 1 or more; the default
> 5 is right when webhooks are set up.

## Sleep and cleanup

Edited on **System → Settings**, group **Sleep & cleanup**. What the cleanup
tasks do is explained in
[Scheduled work, sleep and cleanup](Docs-How-It-Works-Scheduled-Work).

| Key | On screen | Default | Accepted values | Effect |
| --- | --- | --- | --- | --- |
| `idle_sleep_hours` | **Sleep previews idle for (hours)** | 3 (`IDLE_SLEEP_HOURS`) | Whole number; 0 turns sleeping off | A running preview with no visits for this long is put to sleep (container stopped, database kept). Checked every minute. With sleeping off, the running limit is still applied whenever a preview starts or wakes. |
| `stale_after_days` | **Stop branches with no commits for (days)** | 30 | Whole number | A branch whose last commit and last visit are both older than this is stopped as stale. Starred branches are never stale. Checked daily. |
| `stale_delete_after_days` | **Delete stale branches after (days)** | 60 | Whole number | A stale branch whose last commit and last visit are both older than this has its builds deleted and is unselected. A visit or a new commit before then clears the stale mark. Counted from the last commit, not from when it was stopped, so keep it larger than `stale_after_days`. |
| `deleted_branch_grace_hours` | **Keep deleted branches for (hours)** | 24 | Whole number | How long the preview of a branch deleted on GitHub is kept before the branch and its builds are removed. Checked hourly. |
| `failed_log_retention_days` | **Keep failed build logs for (days)** | 14 | Whole number | Failed and removed build records older than this are deleted with their logs. The newest failed build of each branch is always kept. Checked hourly. |
| `image_prune_days` | **Prune unused build images every (days)** | 7 | Whole number (0 behaves like 1) | How often the `prune_images` task removes Docker images the Previewer built that no container uses. |
| `backup_keep_days` | **Keep app database backups for (days)** | 14 | Whole number | How many days of daily backups of the Previewer's own database are kept in the backups folder. |
| `disk_warning_percent` | **Warn when the disk is this full (%)** | 80 | Whole number from 1 to 100 | Above this, a red disk banner shows on the Board and the System page. |
| `disk_min_free_gb` | **Pause new builds below this much free disk (GB)** | 5 | Whole number | While free space on the data disk is below this, new builds wait in the queue instead of starting. |

## Alerts

Edited on **System → Alerts**, one card per channel. See
[Alerts and mail](Docs-Administration-Alerts-And-Mail).

| Key | On screen | Default | Accepted values | Effect |
| --- | --- | --- | --- | --- |
| `slack_webhook_url_enc` | **Slack** card, **Webhook URL** | blank (off) | `https://hooks.slack.com/…`, encrypted | Alerts are posted to this Slack incoming webhook. |
| `teams_webhook_url_enc` | **Microsoft Teams** card | blank (off) | Any `https://` URL, encrypted | Alerts are posted as Adaptive Cards to this Teams Workflows webhook. |
| `discord_webhook_url_enc` | **Discord** card | blank (off) | `https://discord.com/api/webhooks/…`, encrypted | Alerts are posted as embeds to this Discord webhook. |
| `google_chat_webhook_url_enc` | **Google Chat** card | blank (off) | `https://chat.googleapis.com/…`, encrypted | Alerts are posted to this Google Chat space webhook. |
| `alert_webhook_url_enc` | **Other (JSON webhook)** card | blank (off) | Any `http://` or `https://` URL, encrypted | Alerts are POSTed as JSON (`event`, `title`, `detail`, `url`, `project`, `branch`, `build_id`, `odoo_version`). |
| `alert_emails` | **Email** card, **Send alerts to** | blank (off) | Email addresses, stored as `a@x, b@y` | Alerts are emailed to these addresses through the mail server below. |

A blank URL box on save keeps the saved value; **Turn off and remove the saved
URL** stores an empty value (off). URLs are limited to 2,000 characters.

## Sign-in

Edited on **System → Sign-in**. See
[Sign-in with Microsoft and GitHub](Docs-Administration-Sign-In).

| Key | On screen | Default | Accepted values | Effect |
| --- | --- | --- | --- | --- |
| `microsoft_tenant_id` | **Microsoft** card, **Tenant ID** | `MICROSOFT_TENANT_ID` | A GUID | The Entra tenant whose accounts may sign in. |
| `microsoft_client_id` | **Microsoft** card, **Client ID** | `MICROSOFT_CLIENT_ID` | A GUID | The app registration's Application (client) ID. |
| `microsoft_client_secret_enc` | **Microsoft** card, **Client secret** | `MICROSOFT_CLIENT_SECRET` | Up to 500 characters, no spaces; encrypted | The app registration's client secret. |
| `github_client_id` | **GitHub** card, **Client ID** | `GITHUB_CLIENT_ID` | Letters, digits, `.`, `_`, `-` | The OAuth app's Client ID. |
| `github_client_secret_enc` | **GitHub** card, **Client secret** | `GITHUB_CLIENT_SECRET` | Up to 500 characters, no spaces; encrypted | The OAuth app's client secret. |
| `github_signin_org` | **GitHub** card, **Organisation** | `GITHUB_SIGNIN_ORG`, itself `ISWE-Solutions` by default | A GitHub organisation name | Only active members of this organisation may sign in with GitHub. |

For these keys "no row" means "use `.env`". Saving a blank field, or the same
value as `.env`, deletes the row. A blank secret keeps the saved one; **Remove
the saved secret** deletes it. A provider is ready only when all three of its
values are found, in the table or in `.env`.

## Mail

Edited on **System → Mail**. See
[Alerts and mail](Docs-Administration-Alerts-And-Mail#the-mail-server-smtp).

| Key | On screen | Default | Accepted values | Effect |
| --- | --- | --- | --- | --- |
| `smtp_host` | **SMTP server** | blank | A host name, no scheme or port | The SMTP server email is sent through. Required for email. |
| `smtp_port` | **Port** | 587 | 1 to 65535 | The SMTP port. |
| `smtp_security` | **Security** | `starttls` | `starttls`, `ssl` or `none` | STARTTLS after connecting, TLS from the start, or plain (internal relay). |
| `smtp_username` | **Username** | blank | Up to 254 characters | Login name; blank sends without logging in. |
| `smtp_password_enc` | **Password** | blank | Up to 500 characters; encrypted | Login password; required when a username is set. |
| `smtp_from` | **From address** | blank | An address, optionally with a name: `Previewer <previewer@iswe.co.zm>` | The sender of every email. Required for email. Without a name, "Previewer" is used. |

**Save mail settings** writes all of these except the password at once. A
blank password keeps the saved one; **Remove the saved password** empties it.

## AI assistant

Edited on **System → AI assistant**. See
[The System page](Docs-Administration-System#ai-assistant) and
[Architecture](Docs-How-It-Works-Architecture#the-ai-assistant-optional).

| Key | On screen | Default | Accepted values | Effect |
| --- | --- | --- | --- | --- |
| `ai_enabled` | **Switch on the AI assistant** | off (`0`) | Tick box: stored as `1` or `0` | Failed builds show **Explain this failure**, and the worker holds new builds while the model is loaded. Off: no button, and the worker never asks Ollama |
| `ai_model` | **Model** | `qwen2.5-coder:1.5b` | An Ollama model name: lowercase letters, digits, `.`, `_`, `/`, `-`, then an optional `:tag`. Blank means the default | The model Ollama runs. A new model must be downloaded with **Download model** |
| `ai_url` | **Ollama address** | `http://ollama:11434` | `http://` or `https://`, a host and an optional port, nothing after it. A trailing `/` is dropped; blank means the default | Where the app and the worker reach Ollama. Another server here receives the build details |

**Save** writes all three at once. A field with an error saves nothing.
There is no memory setting for the assistant: it borrows the build memory
(see [Isolation, memory and naming](Docs-How-It-Works-Isolation-And-Capacity#the-ai-assistant-borrows-a-build-slot)).
The only memory value is the container cap `AI_MEMORY_LIMIT` in `.env`.

## Changing a setting without the System page

Normally, use the System page: it checks the values (including whether the
limits fit in memory). If the page cannot be reached, a server admin can read
or change a row directly in the Previewer's database, for example:

```bash
cd /opt/previewer
sudo docker compose -f docker-compose.yml exec postgres psql -U previewer previewer -c "SELECT key, value FROM settings WHERE key NOT LIKE '%_enc' ORDER BY key;"
```

Do not edit the `_enc` rows by hand: they are encrypted. Deleting a row makes
the default apply again. Restart the worker after changing
`max_concurrent_builds` this way.
