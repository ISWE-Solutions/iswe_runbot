---
title: Administration
covers: /admin/github-accounts, /admin/github-accounts/new, /admin/github-accounts/{cid}/edit, /admin/versions, /admin/users
---
This chapter covers the three setup pages under **Administration** besides System: the Git credentials the Previewer pulls code with, the Odoo versions you can build on, and the people who can sign in. Every signed-in user can change these, so agree changes with the team.

## Git credentials

A Git credential is a GitHub account plus an access token. The Previewer uses it to read repositories: to list branches, fetch code for builds, read module manifests and, if you turn it on, post commit statuses. Open it from **Git credentials** in the sidebar.

Tokens are stored encrypted and are never shown again after you save them.

### Which credential pulls what

| What is pulled | Credential used |
| --- | --- |
| A project's repository | The project's **Git credential**, or the default one. |
| A dependency repository | The dependency's **Git credential**, or "Same as project": the project's credential. |
| Odoo Enterprise for a version | The credential set for that version on **Odoo versions**, or the default one. |
| A part of a combined preview | The credential chosen for that part, or the default one. |

So most projects need nothing set: they use the default. Pick another credential only for a repository the default account cannot read, or for the Enterprise repository (for example `odoo/enterprise`, which needs an Odoo partner account).

### The list

Each credential shows its name, "default" if it is the default, the GitHub username, the **Last test** result ("✓ authenticated as ..." or the error) and what it is **Used by** (projects, dependencies, Enterprise sources). The actions:

- **Test**: checks the token with GitHub. It shows which account the token belongs to, how many API requests are left this hour and, for a classic token, its scopes. Type a repository in the box next to it (for example `odoo/enterprise`) to also check the token can read that repository.
- **Edit**: change the name, username or token.
- **Make default**: projects, dependencies and Enterprise sources set to Default use it from the next build.
- **Delete**: not offered for the default credential. A credential still chosen by a project, dependency or Enterprise source cannot be deleted; switch those first.

If there are no credentials, only public repositories can be pulled. The first credential you add becomes the default.

### Adding a credential

Press **Add credential**:

| Field | What to enter |
| --- | --- |
| **Name** | For example `Odoo partner account`. Must be unique. |
| **GitHub username** | Shown in the dashboard and compared with the token's owner when you press **Test**. |
| **Token** | A GitHub personal access token (`github_pat_…` or `ghp_…`). When editing, leave it blank to keep the stored one. |

Press **Save**, then **Test**.

### Token scopes

Give the token read-only access to just the repositories it must pull:

- **Fine-grained token** (recommended): repository access to the repositories needed, with permissions **Contents** (read) and **Metadata** (read). Add **Commit statuses** (read and write) if a project uses **Post build results to GitHub**.
- **Classic token**: the `repo` scope for private repositories (it includes `repo:status` for commit statuses).

A fine-grained token can only reach repositories of the owner it was made for. For repositories of the `ISWE-Solutions` organisation, create it with that organisation as the resource owner (an organisation owner may need to approve it).

When a build or sync fails with an access error, the message names the credential it used ("using ...; check it on the Git credentials page"). Press **Test** on that credential with the repository filled in to see why.

## Odoo versions

**Odoo versions** lists the Odoo versions you can build on. Each version has two rows.

### Version, image and demo flags

| Field | What it does |
| --- | --- |
| **Docker image** | The Odoo image builds use, for example `odoo:19`. |
| **Demo on** / **Demo off** | The flags passed to `odoo -i` to load or skip demo data. Odoo 19 and later need `--with-demo` under Demo on; Odoo 18 and older need `--without-demo=all` under Demo off. The page refuses the wrong style, because it would silently break the demo choice of every build. |
| **enabled** | Only enabled versions appear in the version lists. |

Press **Save** on the row. **Pull image** downloads the Docker image in the background; do this once before the first build of a new version. **Delete** removes a version, but only when no project and no branch uses it; earlier builds stay in the history.

To add a version, fill in **Version** (for example `20.0`), **Docker image** (for example `odoo:20`), optionally **Demo on** and **Demo off** (blank picks the right style for the version), and press **Add version**. Then press **Pull image**.

### Enterprise source

The second row of each version says where Enterprise projects get the Odoo Enterprise addons for that version, and which Git credential pulls them:

- **Repository**: blank uses the server's default Enterprise repository (shown on the page).
- **Branch**: blank uses the branch named after the version (for example `19.0`).
- **Credential**: the default one, or another; **+ Add credential** opens the form.

So, for example, 19.0 can come from one repository with one account while 18.0 comes from another. Press **Save**; the page then checks the source and tells you whether it is readable. **Check** tests what is typed in the row without saving. The result shows under the row: "✓ owner/repository @ branch · credential", or the reason it failed. Disabled versions are not checked.

If a version has no working Enterprise source, Enterprise projects on that version fail, and **Try Odoo** offers only Community for it.

## Users

**Users** lists everyone who can sign in, with **Search email or name**. There are no roles: every active user can do everything.

### Adding a user

Under **Add a user**, enter an **Email or username**, an optional **Name** and a **Password** (at least 8 characters), then press **Add user**. A username (3 or more lowercase letters, digits, `.`, `_` or `-`) suits a shared or service login that has no mailbox. No email is sent: share the password with the person securely. They can then sign in with that email or username and the password.

You do not need to add people who sign in with Microsoft or GitHub. Their account is created the first time they sign in, matched by email address. Such accounts have no password, so they can only sign in with Microsoft or GitHub unless you set one.

### Resetting a password

Type a new password (at least 8 characters) in the user's row and press **Save**.

### Deactivating a user

Untick **active** in the user's row and press **Save**. The person can no longer sign in by any method, and their preview pass stops working. Tick **active** again to restore access. Accounts are deactivated, not deleted, so history stays intact.

You cannot deactivate yourself, so there is always at least one person who can sign in.
