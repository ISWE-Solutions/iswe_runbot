<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Notifications and webhooks

The Previewer talks to the outside world in three ways:

- **Out, to GitHub**: commit statuses on each built commit, shown on pull
  requests (per project, off by default).
- **Out, to people**: alerts about builds to Slack, Microsoft Teams, Discord,
  Google Chat, any JSON webhook and email.
- **In, from GitHub**: webhooks that tell it a branch was pushed, created or
  deleted.

This page explains what triggers each one, what is sent, and how failures are
handled. Setting up the channels and the mail server is in
[Alerts and mail](Docs-Administration-Alerts-And-Mail); adding a webhook to a
repository is in [Projects](Docs-Using-Projects).

The code is `previewer/worker/notify.py` (when to notify),
`previewer/alerts.py` (channels and payloads), `previewer/mailer.py` (SMTP),
`previewer/github.py` (`create_commit_status`) and
`previewer/web/routes/webhooks.py` (incoming).

## What triggers a notification

Only builds. The build pipeline calls `notify.build_event(build_id, event)` at
three points:

| Event | When | GitHub commit status | Alert |
| --- | --- | --- | --- |
| `building` | A build thread starts the build | `pending` | none |
| `running` | The new preview is healthy and has replaced the old one | `success` | "fixed" if the previous build failed; otherwise "tests failed" or "tests pass again" if module tests changed; otherwise **none** |
| `failed` | Any step failed and the build was cleaned up | `failure` | "failed", always |

"The previous build" is the branch's newest earlier build that was not
cancelled as "Superseded by a newer build".

Nothing else sends a notification: not sleeping, waking, stopping, cleanup,
a low disk, a failed scheduled task or a stopped worker. Those show only on the
System page. A build failed because the worker restarted mid-build sends
nothing either (see [Known issues](Docs-Known-Issues#a-worker-restart-leaves-github-statuses-pending)).

`build_event` never raises. Any error is logged and the build carries on, so a
broken channel can never fail a build.

## GitHub commit statuses

Turned on per project with **Post build results to GitHub** (project
**Settings** tab). Repository projects only; combined and plain previews post
nothing. The project's Git credential posts them, so its token needs
commit-status access (classic token: `repo:status`; fine-grained: Commit
statuses read and write).

Each build posts to `POST /repos/<owner>/<repo>/statuses/<commit>`:

| Context | On `building` | On `running` | On `failed` |
| --- | --- | --- | --- |
| `odoo-preview/<version>` | `pending`, "Building Odoo 19.0 preview", link to the build page | `success`, "Preview running" (plus " · 9 test(s) passed" when tests ran), link to **the preview** | `failure`, the failure headline, link to the build page |
| `odoo-preview/<version>/tests` | `pending`, "Running module tests" (only when tests are on for the branch) | `success` or `failure` with the test headline, for example "2 failed of 9 tests" | the same, when tests ran before the failure |

The second context exists so that a test failure in **warn** mode, where the
preview still starts, is still visible on the pull request. Descriptions are
cut to 140 characters (GitHub's limit). A body looks like this:

```json
{
  "state": "success",
  "context": "odoo-preview/19.0",
  "description": "Preview running · 9 test(s) passed",
  "target_url": "https://payroll-feature-x.previewer.iswe.co.zm"
}
```

Each call has a 5-second timeout. A status that cannot be posted is logged as
a warning (`commit status for build 412 not posted: …`) and not retried.

## Alerts

### When

| Alert event | Sent when | Title |
| --- | --- | --- |
| `failed` | Every failed build | `Payroll / feature-x: build #412 failed on Odoo 19.0` |
| `fixed` | A build runs and the branch's previous build had failed | `Payroll / feature-x: fixed, build #413 is running on Odoo 19.0` |
| `tests_failed` | A build runs, its module tests failed, and the previous build's had not | `Payroll / feature-x: module tests failed on build #413 (2 failed of 9 tests); the preview is running` |
| `tests_recovered` | A build runs, its tests passed, and the previous build's had failed | `Payroll / feature-x: module tests pass again on build #414 (9 test(s) passed)` |
| `test` | Someone presses **Send test** on System → Alerts | `Test alert from the Previewer` |

A successful build of a branch that was already fine sends nothing, so alerts
stay rare. Only one alert goes per build: "fixed" wins over a test change.

The **detail** of a `failed` alert is the failure headline: the first finding
of [Why it failed](Docs-Using-Failures-And-Tests), with its file and line, for
example `Unknown field in a data record in payroll_zm/data/payroll_data.xml:12:
Invalid field 'amount_x' on model 'hr.payslip'`, or else the first line of the
error summary. The **link** is the build page
(`https://previewer.iswe.co.zm/builds/<id>`), except for "fixed", which links
to the running preview.

### To whom

Every saved channel gets every alert, for every project. There is no
per-project or per-person routing. Webhook URLs are stored Fernet-encrypted in
the `settings` table (`slack_webhook_url_enc`, `teams_webhook_url_enc`,
`discord_webhook_url_enc`, `google_chat_webhook_url_enc`,
`alert_webhook_url_enc`); recipients are in `alert_emails`. URLs are never
shown again or logged.

| Channel | URL accepted | Sent as |
| --- | --- | --- |
| Slack | `https://hooks.slack.com/…` | `{"text": …}` with an emoji per event |
| Microsoft Teams | any `https://` URL (a Teams workflow "Post to a channel when a webhook request is received") | An Adaptive Card 1.4 with a coloured title and an **Open in Previewer** button |
| Discord | `https://discord.com/api/webhooks/…` (also `ptb.`, `canary.`, `discordapp.com`) | One embed, coloured per event |
| Google Chat | `https://chat.googleapis.com/…` | `{"text": …}` with a bold title |
| Other (JSON webhook) | any `http://` or `https://` URL | The plain JSON body below |
| Email | addresses in **Send alerts to**, separated by commas, spaces or semicolons | Plain-text email through System → Mail |

### Sample payloads

The same `failed` alert in each format.

**Other (JSON webhook)**, for Mattermost, n8n, Zapier or your own service:

```json
{
  "event": "failed",
  "title": "Payroll / feature-x: build #412 failed on Odoo 19.0",
  "detail": "Unknown field in a data record in payroll_zm/data/payroll_data.xml:12: Invalid field 'amount_x' on model 'hr.payslip'",
  "url": "https://previewer.iswe.co.zm/builds/412",
  "project": "Payroll",
  "branch": "feature-x",
  "build_id": 412,
  "odoo_version": "19.0"
}
```

`event` is one of `failed`, `fixed`, `tests_failed`, `tests_recovered` or
`test`. `detail` is empty for `fixed`, `tests_failed` and `tests_recovered`.
A `test` alert has empty `project`, `branch` and `odoo_version`, and
`build_id` is `null`. The field `odoo_version` is sent although the help text
on System → Alerts does not list it. The request has no signature or secret
header.

**Slack**:

```json
{
  "text": ":x: Payroll / feature-x: build #412 failed on Odoo 19.0\nUnknown field in a data record in payroll_zm/data/payroll_data.xml:12: Invalid field 'amount_x' on model 'hr.payslip'\nhttps://previewer.iswe.co.zm/builds/412"
}
```

Icons: `:x:` failed, `:white_check_mark:` fixed and tests pass again,
`:warning:` tests failed, `:bell:` test.

**Microsoft Teams**:

```json
{
  "type": "message",
  "attachments": [{
    "contentType": "application/vnd.microsoft.card.adaptive",
    "contentUrl": null,
    "content": {
      "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
      "type": "AdaptiveCard",
      "version": "1.4",
      "body": [
        {"type": "TextBlock", "text": "Payroll / feature-x: build #412 failed on Odoo 19.0",
         "weight": "Bolder", "size": "Medium", "wrap": true, "color": "Attention"},
        {"type": "TextBlock", "text": "Unknown field in a data record in …", "wrap": true}
      ],
      "actions": [{"type": "Action.OpenUrl", "title": "Open in Previewer",
                   "url": "https://previewer.iswe.co.zm/builds/412"}]
    }
  }]
}
```

Colours: `Attention` failed, `Warning` tests failed, `Good` fixed and tests
pass again, `Accent` test.

**Discord**:

```json
{
  "embeds": [{
    "title": "Payroll / feature-x: build #412 failed on Odoo 19.0",
    "description": "Unknown field in a data record in …",
    "url": "https://previewer.iswe.co.zm/builds/412",
    "color": 14233637
  }]
}
```

Colours: red `0xD93025` failed, amber `0xF29900` tests failed, green
`0x1E8E3E` fixed and tests pass again, navy `0x213965` test. The title is cut
to 256 characters and the description to 4000.

**Google Chat**:

```json
{
  "text": "*Payroll / feature-x: build #412 failed on Odoo 19.0*\nUnknown field in a data record in …\nhttps://previewer.iswe.co.zm/builds/412"
}
```

**Email**:

```text
From:    Previewer <the System → Mail From address>
To:      ops@example.com, dev@example.com
Subject: [Previewer] Payroll / feature-x: build #412 failed on Odoo 19.0

Unknown field in a data record in payroll_zm/data/payroll_data.xml:12: Invalid field 'amount_x' on model 'hr.payslip'

https://previewer.iswe.co.zm/builds/412

-- Previewer
```

All recipients are in one `To:` header of one message.

### Delivery and failures

`alerts.deliver` goes through the channels **one after another**, in the order
Slack, Teams, Discord, Google Chat, JSON webhook, email:

- Each webhook is one `POST` with a 5-second timeout. A non-2xx answer or no
  answer counts as failed.
- Email uses the SMTP settings with a 15-second timeout.
- A failed channel never stops the others. Its reason is logged as a warning
  in the worker log (`teams alert (failed) not sent: The webhook answered
  404: …`). There is **no retry** and no record on the build.

The reasons are the same ones **Send test** shows on System → Alerts:

| Reason | Means |
| --- | --- |
| `The webhook answered 404: …` | The service refused the request; the URL is wrong or was deleted |
| `Could not reach the webhook (ConnectTimeout)` | No answer within 5 s, or the address cannot be reached |
| `Email is not set up yet (missing: SMTP server, From address).` | System → Mail is incomplete |
| any mail error below | The mail server refused or could not be reached |

Alerts are sent from the build thread after the build has finished, so a slow
channel holds that build slot for about as long as its timeout before the
next build can start in it.

## Mail

`mailer.py` sends plain-text email over SMTP with the settings from System →
Mail (stored in the `settings` table; the password Fernet-encrypted in
`smtp_password_enc`). It is used by email alerts and by **Send test email**.
Nothing else sends email: there are no password-reset or invitation mails.

| Setting | Default | Notes |
| --- | --- | --- |
| SMTP server (`smtp_host`) | blank | A host name, no `https://`, no port |
| Port (`smtp_port`) | 587 | |
| Security (`smtp_security`) | `starttls` | `starttls` (usually 587), `ssl` (SMTP over TLS, usually 465) or `none` (internal relay, usually 25) |
| Username, password | blank | Login only when a username is set |
| From address (`smtp_from`) | blank | `Name <address>` or just an address. Without a name, the sender shows as "Previewer" |

Mail is ready when the server and the From address are set, and a password
too when there is a username. Until then every send fails with "Email is not
set up yet (missing: …)".

The errors are written to be shown on screen, and never contain the password:

| Error | Usual cause |
| --- | --- |
| `The mail server refused the username or password (535).` | Wrong login, or SMTP sign-in turned off for the mailbox |
| `The mail server refused the From address (…): the account may not be allowed to send as it.` | The From address is not the mailbox, and it has no "send as" right |
| `The mail server refused the recipient …` | A bad or blocked recipient |
| `The mail server does not support STARTTLS here: try SSL/TLS or None.` | Wrong security for the port |
| `TLS failed (…): check the port and security.` | `ssl` on a STARTTLS port, or the other way round |
| `No answer from <host>:<port> within 15s (blocked port or wrong security setting?).` | A firewall blocks the port |
| `Cannot reach <host>:<port>: …` | Wrong host name, or no route |

## Incoming GitHub webhooks

A webhook from GitHub tells the Previewer to look at a repository **now**,
instead of waiting for the next poll (every 5 minutes). It does not carry the
build: it only queues a `sync` job, and the sync decides what to build
([Polling and sync](Docs-How-It-Works-Scheduled-Work#polling-and-sync)).

### Endpoints

| URL | Use |
| --- | --- |
| `POST /api/webhooks/github/<project id>` | The one to use. Shown on each project's **Settings** tab, with its own secret |
| `POST /api/webhooks/github` | Older shared URL, still accepted. The signature is checked against every project's secret |

Both answer on any host name (the dashboard's middleware lets
`/api/webhooks/` through), and need no dashboard login: the signature is the
authentication.

GitHub settings for the webhook: **Payload URL** as shown, **Content type**
`application/json` (`application/x-www-form-urlencoded` also works),
**Secret** as shown (**Reveal**), events **push**, **create** and **delete**
("Let me select individual events"). For a combined preview, add its webhook
to the repository of each part.

Each project gets a random secret when it is created; **Regenerate** makes a
new one (the GitHub webhook must then be updated). Secrets are stored
Fernet-encrypted.

### What happens to a request

```text
GitHub ──POST /api/webhooks/github/7 (X-GitHub-Event, X-Hub-Signature-256)──► app
  body over 25 MB?                          ──► 413
  no X-Hub-Signature-256 header?            ──► 401
  project 7 unknown, or HMAC-SHA256 of the
    raw body with its secret does not match ──► 401
  body not JSON / form payload              ──► 400
  event "ping"                              ──► 200 pong
  repository in the body not used by 7      ──► 202 ignored
  event not push / create / delete          ──► 202 ignored
  sync of project 7 already queued?    yes  ──► 200 already_queued
                                        no  ──► queue sync {project_id: 7} ──► 200 synced
```

The signature is checked on the **raw body before it is parsed** or any
project is looked up by repository, so an unsigned caller learns nothing and
costs nothing. The comparison is constant-time (`hmac.compare_digest`).

"Used by" means: the project's own repository, or, for a combined preview, the
repository of one of its parts. The body's `repository.clone_url`, `html_url`
and `ssh_url` are compared with the project's after normalising.

On the older shared URL, every project whose own secret signed the body and
that uses the repository is synced. If none uses it, the answer is 404 "no
preview builds from …".

### Responses

A `push` that queued a sync:

```json
{"ok": true, "event": "push", "synced": ["payroll"], "already_queued": []}
```

A `push` while a sync of the project is already waiting:

```json
{"ok": true, "event": "push", "synced": [], "already_queued": ["payroll"]}
```

GitHub's `ping` when the webhook is created:

```json
{"ok": true, "message": "pong", "projects": ["payroll"]}
```

Other answers:

| Status | Body |
| --- | --- |
| 202 | `{"ok": true, "ignored": "pull_request"}` (another event) |
| 202 | `{"ok": true, "ignored": "ISWE-Solutions/other_repo is not used by payroll"}` |
| 400 | `{"error": "body is not a GitHub webhook payload"}` |
| 401 | `{"error": "missing or wrong X-Hub-Signature-256 (check the webhook secret)"}` |
| 404 | `{"error": "no preview builds from ISWE-Solutions/other_repo"}` (shared URL only) |
| 413 | `{"error": "payload too large"}` |

GitHub shows these under the webhook's **Recent Deliveries**, which is the
first place to look when pushes do not rebuild. A 401 means the secret on
GitHub and on the project differ.

### Sending a test delivery by hand

To check the endpoint without GitHub, sign a small body with the project's
secret (from **Reveal**) and post it:

```bash
SECRET='<the project webhook secret>'
BODY='{"zen":"test","repository":{}}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
curl -s -X POST https://previewer.iswe.co.zm/api/webhooks/github/<project id> \
  -H 'Content-Type: application/json' -H 'X-GitHub-Event: ping' \
  -H "X-Hub-Signature-256: sha256=$SIG" -d "$BODY"
```

A `ping` queues nothing, so it is safe to send. Use `X-GitHub-Event: push`
only if you want a sync.

## What the webhook does not do

- It does not build by itself. Branches that are not selected, or have
  auto-rebuild off, only get their new commit recorded.
- It does not read the commits in the body. The sync asks GitHub for the
  current branch heads, so a missed or repeated delivery does no harm.
- Pull request events are not used. Commit statuses appear on pull requests
  because they are attached to the commit.
