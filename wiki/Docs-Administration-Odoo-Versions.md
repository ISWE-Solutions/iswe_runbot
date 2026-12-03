<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Odoo versions and Enterprise

**Odoo versions** (under *Administration* in the sidebar, `/admin/versions`)
lists the Odoo versions builds can use. For each version it holds the Docker
image, the flags that switch demo data on or off, whether the version is
offered at all, and where Enterprise projects get the Odoo Enterprise addons.

> [!WARNING]
> **Everyone can change this page**
>
> Every signed-in user can change versions. A wrong image or demo flag
> affects every build on that version. Agree changes with the team first.

## The versions on a new server

The first start of the app creates three versions. They are re-created at
every app start if missing, so a deleted default version comes back after the
next update or restart.

| Version | Docker image | Demo on | Demo off | Enabled |
| --- | --- | --- | --- | --- |
| 18.0 | `odoo:18` | (blank) | `--without-demo=all` | yes |
| 19.0 | `odoo:19` | `--with-demo` | (blank) | yes |
| 20.0 | `odoo:20` | `--with-demo` | (blank) | yes |

Each version takes two rows in the table: the version row, and an
**Enterprise** row under it.

## The version row

| Field | What it does |
| --- | --- |
| **Docker image** | The official Odoo image builds start from, for example `odoo:19`. |
| **Demo on** | Flags added to `odoo -i` when a project, branch or Try Odoo preview asks for demo data. |
| **Demo off** | Flags added when demo data is not wanted. |
| **enabled** | Only enabled versions are offered in the version lists (projects, branches, combined previews, Try Odoo) and have their Enterprise source checked. |

> [!IMPORTANT]
> **Why the demo flags differ**
>
> Odoo 18 and older load demo data unless told `--without-demo=all`. Odoo 19
> and later load none unless told `--with-demo`. The page refuses the wrong
> style ("Odoo 19.0 needs --with-demo under Demo on…", "Odoo 18.0 needs
> --without-demo=all under Demo off…"), because it would silently break the
> demo choice of every build. Check the flags against `odoo --help` in the
> image when in doubt.

### Changing a version

1. Edit **Docker image**, **Demo on**, **Demo off** or tick or untick
   **enabled** on the version row.
2. Press **Save** on that row. The message says "Odoo *version* saved."

The change applies to builds that start afterwards. Running previews keep the
image they were built with until they are rebuilt.

### Pulling the image

Press **Pull image** on the row. The message says "Pulling *image* in the
background."; the pull runs as a `pull` job (see **System → Build queue** and
**Recent jobs**).

- Do this once before the first build of a new version, so the first build
  does not spend minutes downloading. A build pulls a missing image by itself
  too.
- Do it again to fetch a newer image under the same tag. Builds reuse an image
  that is already on the server and do not check for a newer one.

### Adding a version

1. In the form under the table, fill in **Version** (two numbers with a dot,
   for example `21.0`) and **Docker image** (for example `odoo:21`).
2. Leave **Demo on** and **Demo off** blank to get the style for that version
   (`--with-demo` for 19 and later, `--without-demo=all` for 18 and earlier),
   or type your own.
3. Press **Add version**. The message says "Odoo *version* added. Pull its
   image before the first build."
4. Press **Pull image** on the new row.
5. Set the version's Enterprise source if Enterprise projects will use it
   (see below), then press **Check**.

### Removing a version

1. Make sure no project has it as **Default Odoo version** and no branch
   overrides to it. Otherwise the page refuses and lists them: "Odoo
   *version* is still used by project …; change those first."
2. Press **Delete** on the row and confirm.

Earlier builds on that version stay in the history. To stop offering a
version without removing it, untick **enabled** instead. Remember that 18.0,
19.0 and 20.0 come back at the next app start if deleted.

## The Enterprise source

An **Enterprise** project needs the Odoo Enterprise addons for its version.
The **Enterprise** row of each version says where they come from and which
[Git credential](Docs-Administration-Git-Credentials) pulls them.

The row has three boxes after the word **Enterprise**. They have no labels
on screen; their grey placeholder text shows what a blank box means.

| Box | Blank means |
| --- | --- |
| Repository (first box) | The server's default Enterprise repository, set by `ENTERPRISE_REPO_URL` in the server's `.env` and named in the text at the top of the page. On the live server that is `ISWE-Solutions/enterprise_addons`. |
| Branch (second box) | The branch named after the version, for example `19.0`. |
| Git credential (the list) | **Use the default credential (…)**. On the live server that is the shared **ISWE dev** account. |

So on the live server, with every field blank, Odoo 19.0 Enterprise comes from
branch `19.0` of `ISWE-Solutions/enterprise_addons`, pulled with the default
credential. Each version can be pointed elsewhere separately: for example
19.0 from `odoo/enterprise` with an Odoo partner account, while 18.0 stays on
ISWE's copy.

### Setting or changing a version's source

1. Fill in the **Enterprise** row: a GitHub repository address (or leave it
   blank), a branch (or blank), and pick a credential. **+ Add credential**
   opens the Git credential form if the account you need is not there yet.
2. Press **Check** to test what is typed without saving. "Asking GitHub…"
   shows while it runs.
3. Press **Save**. The page saves and checks again, and says either "Odoo
   *version* Enterprise source saved: *owner/repository* @ *branch* is
   readable with credential '…'." or "… saved, but:" with the reason.

### Reading the result under the row

| Result | Meaning |
| --- | --- |
| ✓ *owner/repository* @ *branch* · credential '…' | Enterprise builds on this version can fetch the addons. |
| ✗ Cannot read *owner/repository* with credential '…': … | The credential cannot read the repository. Test it on [Git credentials](Docs-Administration-Git-Credentials). |
| ✗ *repository* is readable but has no *branch* branch | Create the branch in the repository, or type the branch to use. |
| No Enterprise repository set (and no ENTERPRISE_REPO_URL on the server) | Nothing is configured for this version. |
| ✗ Could not reach GitHub: … | A network problem; try again. |
| Version disabled: not checked. | Disabled versions are not checked. |

The status shown when the page opens is cached for about five minutes.
**Check** and **Save** always ask GitHub again.

If a version has no working Enterprise source, Enterprise builds on it fail
with a hint to open **Odoo versions**, and **Try Odoo** refuses Enterprise for
that version ("Enterprise is not available for Odoo *version*: …").

## See also

- [Projects](Docs-Using-Projects): the **Default Odoo version** and
  **Edition** of a project, and per-branch version overrides.
- [A build, step by step](Docs-How-It-Works-Build-Pipeline): how the image,
  the Enterprise addons and the demo flags are used during a build.
- [Environment variables](Docs-Reference-Environment): `ENTERPRISE_REPO_URL`.
