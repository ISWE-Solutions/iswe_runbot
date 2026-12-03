<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Sign-in with Microsoft and GitHub

Besides email and password, people can sign in to the Previewer with their
Microsoft account (ISWE's Microsoft 365 / Entra ID tenant) or their GitHub
account (members of one GitHub organisation). Each provider needs an app
registered with that provider, and three values copied into
**System → Sign-in**.

What people see on the sign-in page is described in
[Signing in, the Board and previews](Docs-Using-Signing-In-And-The-Board).

## Who is allowed in

| Way in | Who can sign in | Account |
| --- | --- | --- |
| **Sign in with Microsoft** | Anyone whose Microsoft account signs in to the tenant set in **Tenant ID**. Accounts of other organisations are refused ("That Microsoft account belongs to another organisation."). | Created at the first sign-in, matched by the `email` claim, or `preferred_username` when there is no email. |
| **Sign in with GitHub** | Only **active members** of the GitHub organisation set in **Organisation** (by default `ISWE-Solutions`), and only with a **verified primary email address** on GitHub. | Created at the first sign-in, matched by that email address. |
| Email or username and password | Anyone with a password account on [Users](Docs-Administration-Users). | Added by hand. |

In every case the account must be **active**. A deactivated account is refused
whatever way it signs in ("Your account is disabled."). There are no roles:
whoever gets in can do everything.

Accounts are matched by email address with case ignored, so one person
signing in with Microsoft and with GitHub (same email) has one account.
Accounts created this way have no password.

> [!TIP]
> **Locking someone out**
>
> Removing a person from the Microsoft tenant or the GitHub organisation
> stops their **next** sign-in, but a sign-in already made stays valid for
> up to 14 days. To lock someone out at once, untick **active** on
> [Users](Docs-Administration-Users).

## The Sign-in tab

Open **System → Sign-in**. There is one card per provider:

- the provider's name and **Ready** or **Not set up**, with "Still needed: …"
  naming the missing values;
- the address to register with the provider: **Redirect URI to register**
  (Microsoft) or **Authorization callback URL to register** (GitHub). Click it
  to select it, then copy it exactly;
- the fields, and a **How to set it up** section (open while the provider is
  not set up);
- **Save Microsoft** or **Save GitHub**.

A save applies at once, with no restart. When a provider becomes ready, the
message says "… sign-in saved and ready: the login page shows the button now."
Until then the button on the sign-in page is greyed out, with a line saying
which provider is not set up.

### Blank fields and the server's `.env`

Each value can also be set in the server's `.env` file. The tab wins where it
has a value; a blank field uses the `.env` value.

| Note next to the field | Meaning |
| --- | --- |
| "· from server .env" | The value shown comes from `.env`; nothing is saved in the database. |
| "· default" | The built-in default (only **Organisation**: `ISWE-Solutions`). |
| "· Saved (encrypted)" | A client secret is saved in the database. |
| "· not set" | No client secret anywhere. |

Saving a value identical to the `.env` value, or a blank field, removes the
saved value so `.env` applies again. The `.env` names are listed in
[Environment variables](Docs-Reference-Environment).

Client secrets are stored encrypted and never shown again. Leave **Client
secret** blank to keep the current one. Tick **Remove the saved secret** and
save to delete it; the `.env` secret then applies again, if there is one.

### The callback addresses

The address to register is the Previewer's own address plus
`/auth/microsoft/callback` or `/auth/github/callback`. On the live server:

| Provider | Address to register |
| --- | --- |
| Microsoft | `https://previewer.iswe.co.zm/auth/microsoft/callback` |
| GitHub | `https://previewer.iswe.co.zm/auth/github/callback` |

Always copy the address from the card: it is built from the server's
`DOMAIN`, and starts with `https://` only when `PUBLIC_HTTPS` (or
`TLS_ENABLED`) is on in `.env`. On a local copy it is something like
`http://preview.localhost/auth/github/callback`, and that address needs its
own registration with the provider.

## Setting up Microsoft sign-in

You need rights to register applications in ISWE's Microsoft Entra tenant.

1. In the Microsoft Entra admin center, go to **App registrations** →
   **New registration**.
2. **Name**: for example `Previewer`.
3. **Supported account types**: **Accounts in this organizational directory
   only** (single tenant).
4. **Redirect URI**: platform **Web**, and paste the **Redirect URI to
   register** from the Microsoft card. Microsoft refuses any other address.
5. Press **Register**.
6. Go to **Certificates & secrets** → **New client secret**, choose an expiry,
   and press **Add**. Copy the secret's **Value** at once (not its **Secret
   ID**); Entra shows it only once.
7. On the app's **Overview** page, note the **Directory (tenant) ID** and the
   **Application (client) ID**. Both are GUIDs.
8. In the Previewer, open **System → Sign-in** and fill in the **Microsoft**
   card:

    | Field | Value |
    | --- | --- |
    | **Tenant ID** | The **Directory (tenant) ID**: a GUID, not a domain name such as `iswe.co.zm`. |
    | **Client ID** | The **Application (client) ID**. |
    | **Client secret** | The secret's **Value**. |

9. Press **Save Microsoft**. The card shows **Ready**.
10. Open the sign-in page in a private window and try **Sign in with
    Microsoft**.

The default delegated permissions (`openid`, `email`, `profile`) are enough;
no admin consent for extra API permissions is needed.

> [!TIP]
> **Only some people in the tenant**
>
> By default everyone in the tenant can sign in, including guest accounts
> invited into it. To allow only chosen people or groups, open the app under
> **Enterprise applications** in Entra, set **Assignment required** to
> **Yes**, and assign the users or groups.

> [!WARNING]
> **Client secrets expire**
>
> The Microsoft client secret stops working on the expiry date chosen in
> step 6, and Microsoft sign-in then fails. Note the date, and before it
> passes create a new secret in Entra and paste it into **Client secret**.

The fields are checked when you save: "Must be the Directory (tenant) ID, a
GUID, not a domain", "Must be the Application (client) ID, a GUID", "Paste the
secret's Value exactly (no spaces)".

## Setting up GitHub sign-in

You need to be an owner of the GitHub organisation (or have the right to
manage its OAuth apps).

1. On GitHub, open the organisation (for example `ISWE-Solutions`) →
   **Settings** → **Developer settings** → **OAuth Apps** → **New OAuth App**.
2. Fill in:
    - **Application name**: for example `Previewer`.
    - **Homepage URL**: the Previewer's address, `https://previewer.iswe.co.zm`
      on the live server.
    - **Authorization callback URL**: the **Authorization callback URL to
      register** from the GitHub card.
3. Press **Register application**.
4. Press **Generate a new client secret** and copy it at once.
5. In the Previewer, open **System → Sign-in** and fill in the **GitHub**
   card:

    | Field | Value |
    | --- | --- |
    | **Client ID** | The OAuth app's **Client ID**. |
    | **Client secret** | The secret from step 4. |
    | **Organisation** | The organisation whose active members may sign in. Blank uses the `.env` value, by default `ISWE-Solutions`. |

6. Press **Save GitHub**. The card shows **Ready**.
7. Try **Sign in with GitHub** in a private window. The first time, GitHub
   asks the person to authorise the app; it asks for read access to their
   organisation membership and email addresses (`read:org user:email`).

Register the app under the organisation, as above. If it is registered under
a personal account and the organisation restricts third-party OAuth apps, the
membership check fails for everyone ("… is not an active member of …") until
an organisation owner approves the app.

The fields are checked when you save: "Must be the OAuth App's Client ID
(letters, digits, dots)", "A GitHub organisation name, like ISWE-Solutions".

> [!NOTE]
> **Two different GitHub things**
>
> This OAuth app is only for signing in to the Previewer. Pulling code uses
> the tokens on [Git credentials](Docs-Administration-Git-Credentials). The two are
> unrelated: changing one never affects the other.

## When sign-in fails

The reason shows in red on the sign-in page, and is written to the app's log.

| Message | What to check |
| --- | --- |
| … sign-in is not set up yet. | **System → Sign-in**: the card is **Not set up**; fill in what "Still needed" names. |
| Microsoft refused the sign-in (HTTP 401, invalid_client). | The client secret is wrong or expired: create a new one and save it. |
| Microsoft or GitHub shows its own error about the redirect URI | The address registered with the provider does not match the card's address exactly (check `http` / `https`). |
| That Microsoft account belongs to another organisation. | The person used a personal or other company account. |
| The Microsoft sign-in was meant for another application. | **Client ID** does not match the app registration. |
| Your Microsoft account has no email address. | The account has neither an email nor a user name with `@`. |
| Your GitHub account … is not an active member of …. | The person is not in the organisation, has a pending invitation, or the organisation restricts OAuth apps (see above). |
| Your GitHub account … has no verified primary email address. | The person must verify their primary email on GitHub. |
| GitHub refused the sign-in (HTTP …, …). | Client ID or secret wrong, or the callback URL does not match. |
| That … sign-in expired or was started in another window. Please try again. | Start again from the same browser window. |
| Your account is disabled. | Someone unticked **active** on [Users](Docs-Administration-Users). |

If a saved secret can no longer be decrypted (the server's `ENCRYPTION_KEY`
changed), the provider shows as **Not set up** with "Client secret" missing:
save the secret again.
