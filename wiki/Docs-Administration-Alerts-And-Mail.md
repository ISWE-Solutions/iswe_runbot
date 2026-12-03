<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Alerts and mail

The Previewer can tell the team about builds without anyone watching the
Board. Alerts go to chat channels (Slack, Microsoft Teams, Discord, Google
Chat), to any service that accepts a JSON webhook, and by email. Both are set
up on the **System** page: channels on the **Alerts** tab, the mail server on
the **Mail** tab.

> [!CAUTION]
> **Do not send tests on the live server just to check**
>
> **Send test** (on an alert channel) and **Send test email** (on **Mail**)
> send **real messages** to real channels and mailboxes. On
> `https://previewer.iswe.co.zm`, never press them just to see whether
> something works. First look at what is already set: the **On** / **Off**
> badge of each channel, **Set up** / **Not set up** on **Mail**, and the
> worker logs. Send a test only when you have just changed a channel or the
> mail server and the people in that channel expect it.

Every signed-in user can change these settings. A save applies at once, with
no restart.

## Which events send an alert

| Event | When | Link in the alert |
| --- | --- | --- |
| Build failed | Every build that fails, including repeated failures of the same branch. The alert carries the **Why it failed** headline (for example the first problem and its file and line). | The build page |
| Fixed | The first build that runs after the branch's previous build failed. | The preview |
| Module tests failed | A build runs, but its module tests fail and the previous build's tests did not. The preview is running. | The build page |
| Module tests pass again | A build's module tests pass after the previous build's tests failed. | The build page |

Each alert names the project, the branch, the build number and the Odoo
version, for example "Payroll / v19-overtime: build #412 failed on Odoo 19.0".
A successful build of a branch that was already fine sends nothing, so alerts
stay rare and worth reading.

Every channel that is set up gets every alert. There is no per-project or
per-channel filter.

How the alerts fit with GitHub commit statuses and webhooks is described in
[Notifications and webhooks](Docs-How-It-Works-Notifications).

## Setting up a chat or webhook channel

Each channel has a card on **System → Alerts** with its name, an **On** or
**Off** badge, a **Webhook URL** box, a line saying where to get the URL,
**Save**, and **Send test** once a URL is saved.

1. Create the webhook in the chat service (see the table below) and copy its
   URL.
2. Open **System → Alerts** and find the channel's card.
3. Paste the URL into **Webhook URL**.
4. Press **Save**. The message says "*Channel* alerts saved."; the card now
   shows **On** and "· Saved (encrypted)".

| Channel | Where to get the URL | The URL must look like |
| --- | --- | --- |
| **Slack** | Slack → Apps → Incoming Webhooks → Add to a channel; copy the Webhook URL. | `https://hooks.slack.com/…` |
| **Microsoft Teams** | In the channel: ⋯ → Workflows → "Post to a channel when a webhook request is received"; copy the URL it shows at the end. | any `https://…` address (Workflows URLs are usually on `logic.azure.com`) |
| **Discord** | Channel settings → Integrations → Webhooks → New Webhook → Copy Webhook URL. | `https://discord.com/api/webhooks/…` |
| **Google Chat** | In the space: Apps & integrations → Webhooks → Add webhook; copy its URL. | `https://chat.googleapis.com/…` |
| **Other (JSON webhook)** | Any service that accepts a JSON POST: Mattermost, Rocket.Chat, n8n, Zapier or your own. | any `http://…` or `https://…` address |

A URL that does not match is refused with a red line under the box, for
example "A Discord webhook URL (https://discord.com/api/webhooks/…)".

Webhook URLs are secrets (anyone with one can post to the channel), so they
are stored encrypted and never shown again.

### Changing or removing a channel

- **Replace the URL**: paste the new one and press **Save**. A blank box
  ("Blank keeps the saved URL") keeps the saved one.
- **Turn a channel off**: tick **Turn off and remove the saved URL** and press
  **Save**. The card shows **Off**.

### What each channel receives

| Channel | Message |
| --- | --- |
| Slack | A text message: an icon, the title, the detail line and the link. |
| Microsoft Teams | An Adaptive Card with the title (coloured by event), the detail and an **Open in Previewer** button. |
| Discord | An embed with the title linked, the detail, and a colour by event (red failed, amber tests failed, green fixed). |
| Google Chat | A text message: the title in bold, the detail and the link. |
| Other (JSON webhook) | A JSON object with the fields `event`, `title`, `detail`, `url`, `project`, `branch`, `build_id` and `odoo_version`. `event` is `failed`, `fixed`, `tests_failed`, `tests_recovered`, or `test` for a test alert. |

Example JSON webhook body:

```json
{
  "event": "failed",
  "title": "Payroll / v19-overtime: build #412 failed on Odoo 19.0",
  "detail": "XML syntax error in payroll_zm/views/payslip.xml:42: …",
  "url": "https://previewer.iswe.co.zm/builds/412",
  "project": "Payroll",
  "branch": "v19-overtime",
  "build_id": 412,
  "odoo_version": "19.0"
}
```

## Email alerts

The **Email** card sends the same alerts by email. It needs the mail server
set up on the **Mail** tab first.

1. Set up the mail server (see [The mail server (SMTP)](#the-mail-server-smtp)).
2. Open **System → Alerts** and find the **Email** card.
3. Type the addresses in **Send alerts to**, separated by commas, for example
   a team mailbox.
4. Press **Save**. The message says "Email alerts saved."

The card shows **On** only when there are addresses **and** the mail server is
set up. Until the mail server is ready, the card says "The mail server is not
set up yet (missing: …)" with a link to the **Mail** tab. An entry that is not
an email address is refused ("Not an email address: …"); duplicates are
dropped. To stop email alerts, empty the box and press **Save**.

Each email has the subject `[Previewer] ` followed by the alert title, and a
body with the detail and the link.

## Sending a test alert

> [!WARNING]
> **Real message**
>
> A test alert posts to the real channel or mails the real addresses. On the
> live server, only do it right after changing that channel, and warn the
> people in it first.

1. Save the channel first. **Send test** only appears on a card with a saved
   URL (or, for **Email**, saved addresses).
2. Press **Send test** on that card. It sends "Test alert from the Previewer"
   to that channel only.
3. Read the line under the button:

    | Result | Meaning |
    | --- | --- |
    | ✓ Sent. Check the channel. | The service accepted it. Check that it arrived where you expected. |
    | The webhook answered 404: … | The service refused it. The URL is wrong, or the webhook was deleted. Create a new one and save it. |
    | Could not reach the webhook (…) | No answer within 5 seconds, or a network error. |
    | Email is not set up yet (missing: …) | Finish the **Mail** tab first. |
    | Nothing saved for this channel yet. | Save a URL first. |

A broken channel never stops the others from getting their alerts. When a real
alert cannot be delivered, the reason is written to the worker's log
("… alert (failed) not sent: …"); see
[Health, logs and housekeeping](Docs-Operations-Health-Logs-Housekeeping).

## The mail server (SMTP)

**System → Mail** sets the mail server the Previewer sends email through.
The Previewer only sends email for alerts and the test email: adding a user
sends no email, and there is no password-reset email.

The **Mail server (SMTP)** card shows **Set up**, or **Not set up** with
"Still needed: …". It is set up when **SMTP server** and **From address** are
filled in, and, if a **Username** is given, a password is saved too.

1. Open **System → Mail**.
2. Fill in the fields:

    | Field | What to enter |
    | --- | --- |
    | **SMTP server** | The host name only, for example `smtp.office365.com` (Microsoft 365) or `smtp.gmail.com` (Gmail / Google Workspace). No `https://`, no port. |
    | **Port** | 587 with STARTTLS, 465 with SSL/TLS, 25 for an internal relay. Default 587. |
    | **Security** | **STARTTLS (usually port 587)** (default), **SSL/TLS (usually port 465)** or **None (internal relay, usually port 25)**. |
    | **Username** | Usually the full mailbox address. Blank for a relay that needs no login. |
    | **Password** | The mailbox password, or an app password when the mailbox uses multi-factor sign-in. |
    | **From address** | Who alerts come from, for example `Previewer <previewer@iswe.co.zm>`. The account above must be allowed to send as it. Without a name, the name "Previewer" is used. |

3. Press **Save mail settings**. The message says "Mail settings saved. Send a
   test email to check them." or "Mail settings saved. Still needed: …".

A field that is not valid comes back with a red line, for example "A host
name like smtp.office365.com, without https:// or a port", "A port number,
usually 587, 465 or 25" or "An email address, optionally with a name:
Previewer <previewer@iswe.co.zm>". Nothing is saved until every field is
valid.

The password is stored encrypted and never shown again ("· Saved
(encrypted)"). Leave **Password** blank to keep the saved one; tick **Remove
the saved password** and save to clear it.

### A Microsoft 365 mailbox

The **Microsoft 365 mailbox** section on the card gives the same steps:

1. **SMTP server** `smtp.office365.com`, **Port** 587, **Security** STARTTLS.
2. **Username** and **From address**: the mailbox address, for example
   `previewer@iswe.co.zm`.
3. In the Microsoft 365 admin center → Users → the mailbox → Mail → Manage
   email apps, tick **Authenticated SMTP**.
4. If sign-in is refused because security defaults are on, ask the Microsoft
   365 admin for an app password or an SMTP relay.

### Sending a test email

> [!WARNING]
> **Real email**
>
> **Send test email** sends a real message. On the live server, only use it
> right after changing the mail settings, and send it to your own address.

1. Press **Save mail settings** first: the test uses the **saved** settings,
   and the button stays disabled ("Save the mail settings first") until the
   mail server is set up.
2. Under **Send a test email**, check **Send to**. It is filled in with your
   own address when your account has one.
3. Press **Send test email**. It sends one message, "Previewer test email".
4. Read the line below:

    | Result | What to do |
    | --- | --- |
    | ✓ Sent to …. Check the inbox (and the spam folder). | Check it arrived. |
    | The mail server refused the username or password (535). | Wrong password, or the mailbox needs an app password or **Authenticated SMTP**. |
    | The mail server refused the From address (…): the account may not be allowed to send as it. | Use the mailbox's own address, or give the account "send as" rights. |
    | The mail server refused the recipient …. | The recipient address is wrong or not allowed. |
    | The mail server does not support STARTTLS here: try SSL/TLS or None. | Change **Security** (and usually **Port**). |
    | TLS failed (…): check the port and security. | Port and **Security** do not match (465 needs SSL/TLS, 587 needs STARTTLS). |
    | No answer from *host*:*port* within 15s (blocked port or wrong security setting?). | The server's network blocks that port, or the security setting is wrong. |
    | Cannot reach *host*:*port*: …. | Wrong host name, or the server is unreachable. |

## See also

- [The System page and its settings](Docs-Administration-System)
- [Runtime settings](Docs-Reference-Settings#alerts): how the channel URLs,
  recipients and SMTP values are stored.
