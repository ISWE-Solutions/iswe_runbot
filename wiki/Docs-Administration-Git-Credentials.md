<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Git credentials

A **Git credential** is a GitHub account plus an access token. The Previewer
uses it to read repositories: to list branches, fetch code for builds, read
module manifests, fetch the Odoo Enterprise addons and, when a project asks
for it, post commit statuses on GitHub.

Open it from **Git credentials** under *Administration* in the sidebar
(`/admin/github-accounts`; `/admin/credentials` leads there too).

> [!WARNING]
> **Everyone can change this page**
>
> There are no roles: every signed-in user can add, change, make default and
> delete credentials. A wrong token on the default credential breaks every
> build on the server. Agree changes with the team first.

## Which credential pulls what

| What is pulled | Credential used |
| --- | --- |
| A project's repository | The project's **Git credential**, or the default one when it is left on the default. |
| A dependency repository | The dependency's **Git credential**, or **Same as project**: the project's credential (which may itself be the default). |
| Odoo Enterprise for a version | The credential set for that version on [Odoo versions](Docs-Administration-Odoo-Versions), or the default one. |
| A part of a combined preview | The credential chosen for that part, or the default one. |
| Commit statuses on GitHub | The project's credential (see **Post build results to GitHub** in [Projects](Docs-Using-Projects)). |

Most projects need nothing set: they use the default. Pick another credential
only for a repository the default account cannot read, or for an Enterprise
repository that needs a different account (for example `odoo/enterprise`,
which needs an Odoo partner account).

If there is no credential at all, only public repositories can be pulled.

> [!IMPORTANT]
> **The default on the live server**
>
> On `https://previewer.iswe.co.zm` the default credential is the shared
> **ISWE dev** GitHub machine account. It can read ISWE's repositories,
> including `ISWE-Solutions/enterprise_addons`. Its token is kept only in
> the Previewer (encrypted) and with the server admins; never paste it into
> tickets, chats or documents.

## The list

The page shows one row per credential, the default first.

| Column | What it shows |
| --- | --- |
| **Credential** | The name, a **default** badge on the default one, and the GitHub username (or "no username set"). |
| **Last test** | "✓ authenticated as …" or "✗" with the error from the last **Test**, and how long ago. "not tested yet" until someone presses **Test**. An amber line warns when the username does not match the token's owner. |
| **Used by** | Where the credential is chosen: "*n* project(s)", "*n* dependency/dependencies", "Enterprise 18.0, 19.0". The default also shows "*n* project(s) via Default" and "Enterprise sources set to Default". "not used" when nothing chooses it. |
| **Actions** | **Test**, **Edit**, and for any credential but the default, **Make default** and **Delete**. |

**Search name or username** filters the list. It shows 10 rows a page.

## Adding a credential

1. Create the token on GitHub first (see [Token scopes](#token-scopes)).
2. Press **Add credential**.
3. Fill in the form:

    | Field | What to enter |
    | --- | --- |
    | **Name** | A name people will recognise, for example `Odoo partner account`. Must be unique. |
    | **GitHub username** | The account the token belongs to. Optional; it is shown in the dashboard and compared with the token's owner when you press **Test**. |
    | **Token** | A GitHub personal access token (`github_pat_…` or `ghp_…`). Required for a new credential. |

4. Press **Save**. The message says "Git credential … added. Press Test to
   check it."; the very first credential is added "as the default".
5. Press **Test** on the new row (see below).

Tokens are stored encrypted and never shown again, not even to the person who
saved them.

## Testing a credential

1. Optionally, type a repository in the box next to **Test**, as a GitHub
   address: `https://github.com/ISWE-Solutions/enterprise_addons` or
   `github.com/odoo/enterprise`.

    > **Warning: Type the address, not just `owner/name`**
    >
    > The box's placeholder suggests `odoo/enterprise`, but the code only
    > recognises addresses that contain `github.com`. A bare `owner/name`
    > gives "✗ … Not a GitHub repository URL" even when the token can read
    > the repository. The token check itself still runs.

2. Press **Test**. The result appears under **Last test**:
    - "✓ Authenticated as *login*", or "✗" with the reason, for example
      "GitHub rejected the token (401): expired or revoked?".
    - "API rate limit: *n* of *m* requests left this hour".
    - "Classic token scopes: …" for a classic token.
    - An amber warning when **GitHub username** does not match the token's
      owner.
    - With a repository typed in: "✓ Can read *owner/name* (private, default
      branch main)", or why not.

The result is saved, so the **Last test** column shows it to everyone until
the next test.

## Editing a credential

1. Press **Edit** on the row.
2. Change **Name** or **GitHub username** as needed.
3. To replace the token, paste the new one into **Token**. Leave it blank
   ("Stored — leave blank to keep") to keep the stored token.
4. Press **Save**. A new token clears the old **Last test** result; press
   **Test** again.

Builds that start after the save use the new token.

## Making another credential the default

1. Press **Make default** on its row.
2. The message confirms it: projects, dependencies and Enterprise sources set
   to Default use it from the next build.

There is always exactly one default once any credential exists.

## Deleting a credential

1. Make sure nothing chooses it: the **Used by** column must say "not used".
   Switch any project, dependency or Enterprise source to another credential
   first.
2. Press **Delete** and confirm.

The Previewer refuses to delete:

- the default credential ("Make another account the default first"); the
  button is not shown on its row;
- a credential still chosen by a project, a dependency or an Enterprise
  source; the message lists them.

## Token scopes

Give the token read-only access to just the repositories it must pull.

- **Fine-grained token** (recommended): **Repository access** to the
  repositories needed, with the permissions **Contents** (read) and
  **Metadata** (read). Add **Commit statuses** (read and write) if a project
  uses **Post build results to GitHub**.
- **Classic token**: the `repo` scope for private repositories (it includes
  `repo:status` for commit statuses).

A fine-grained token only reaches repositories of the owner it was made for.
For repositories of the `ISWE-Solutions` organisation, choose that
organisation as the **Resource owner** when creating it; an organisation owner
may have to approve the token before it works.

Tokens expire. Note the expiry date when you create one, and replace it with
**Edit** before then.

> [!NOTE]
> **Not the same as GitHub sign-in**
>
> The GitHub OAuth app on [System → Sign-in](Docs-Administration-Sign-In) only lets people
> sign in. It is not used to pull code, and Git credentials are not used to
> sign in.

## When a build or sync fails with an access error

A build that cannot read a repository fails with a message such as
"GitHub refused access to *owner/name* with credential 'ISWE dev' (…). The
repository may not exist, or the token is expired or cannot read it (needs
Contents: read). Check the account on the Git credentials page." A failed
`sync` job (on **System → Recent jobs**) says "using credential '…'; check it
on the Git credentials page".

1. Note which credential the message names.
2. On **Git credentials**, type the repository's GitHub address into that
   credential's box and press **Test**.
3. Fix what the test shows: replace an expired token with **Edit**, give the
   token access to the repository on GitHub, or choose another credential on
   the project, the dependency or the Odoo version.
4. Rebuild the branch.

## Where the first credential comes from

On the very first start of a new server, if the server's `.env` file has
`GITHUB_TOKEN` (and optionally `GITHUB_USERNAME`) set and no credential exists
yet, the Previewer creates a credential named **Default** from them. After
that, `.env` is no longer read for this: manage credentials on this page. See
[Environment variables](Docs-Reference-Environment).
