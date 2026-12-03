<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Users

**Users** (under *Administration* in the sidebar, `/admin/users`) lists
everyone who can sign in to the Previewer, and lets you add password
accounts, set passwords and lock people out.

> [!NOTE]
> **No roles**
>
> There are no user roles. Every active user can do everything, including
> this page. A user is either **active** (can sign in) or not.

## Who needs an account here

| How the person signs in | What you do on **Users** |
| --- | --- |
| **Sign in with Microsoft** (ISWE's Microsoft 365 tenant) | Nothing. The account is created the first time they sign in. |
| **Sign in with GitHub** (active member of the GitHub organisation set on [System → Sign-in](Docs-Administration-Sign-In)) | Nothing. The account is created the first time they sign in. |
| Email or username and password | Add them with **Add a user**. |

Accounts are matched by email address, case ignored. Someone who first signs
in with Microsoft and later with GitHub gets the same account if both give the
same email address. Accounts created by Microsoft or GitHub sign-in have no
password, so they cannot use the password form until someone sets one here.

How people sign in is described in
[Signing in, the Board and previews](Docs-Using-Signing-In-And-The-Board).

## The list

| Column | What it shows |
| --- | --- |
| **User** | The email address or username, and below it the name; "(you)" marks your own account. |
| **Active · new password** | The **active** tick box, a **new password (optional)** box and **Save**. |

**Search email or name** filters the list. It shows 10 users a page, sorted by
email address.

## Adding a user

Use this for people without a Microsoft or GitHub account the Previewer
accepts, and for shared or service logins.

1. Scroll to **Add a user** under the list.
2. Fill in:

    | Field | What to enter |
    | --- | --- |
    | **Email or username** | An email address, or a username: 3 to 64 characters, lowercase letters, digits, `.`, `_` or `-`, starting with a letter or digit. A username suits a shared or service login with no mailbox. Stored in lowercase. |
    | **Name** | Optional, shown under the email in the list. |
    | **Password** | At least 8 characters. |

3. Press **Add user**. The message says "*email* added. Share the password
   with them securely."
4. Give the person the password over a secure channel. **No email is sent.**

They can now sign in with that email or username and the password, under the
divider on the sign-in page. An address that already has an account is refused
("… already has an account.").

## Setting or resetting a password

1. Find the user (use **Search email or name**).
2. Type the new password, at least 8 characters, in **new password
   (optional)** on their row.
3. Leave **active** as it is, and press **Save**. The message says "*email*
   saved."

This is also how you give a Microsoft or GitHub account a password, so the
person can use the password form too.

> [!TIP]
> **Save sends the whole row**
>
> **Save** stores both the **active** tick box and the password box of that
> row. A blank password box keeps the current password.

## Deactivating a user

1. Find the user.
2. Untick **active** on their row.
3. Press **Save**.

From then on:

- the person cannot sign in by any method. Microsoft and GitHub sign-in show
  "Your account is disabled."; the password form shows "Wrong email, username
  or password.";
- if they are signed in, the next page they open sends them to the sign-in
  page;
- their preview pass stops working within about 30 seconds, so they cannot
  open previews that need a Previewer sign-in.

To restore access, tick **active** again and press **Save**.

Accounts are never deleted, only deactivated, so the history stays intact.

You cannot deactivate yourself ("You cannot deactivate yourself."), so there is
always at least one person who can sign in.

## When nobody can sign in

If every account is locked out (for example Microsoft sign-in broke and nobody
has a password), a server admin can create or reset a password account from
the server. In `/opt/previewer` on the VM:

```bash
sudo docker compose -f docker-compose.yml exec app python -m previewer.cli create-user --email someone@iswesolutions.com --name "Their name"
```

It asks for the password (at least 8 characters). For an existing account it
sets the new password and makes the account active again. See
[The production server](Docs-Operations-Production).
