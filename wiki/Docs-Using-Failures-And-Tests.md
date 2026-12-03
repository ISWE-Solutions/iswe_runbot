<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; edit those docs, not this page. -->

# Why a build failed, and module tests

When a build fails, the Previewer reads the build log and tells you what went
wrong, where, and how to fix it. If the optional AI assistant is switched on,
you can also ask it to explain the failure in plain words. Separately, every
build runs the tests of the project's own modules and reports them. This page
explains all three.

## When a build fails

- The build is marked **failed** and the branch's previous preview, if any,
  **stays up**: testers keep working on the last good build.
- The Board card turns red with a one-line reason.
- The build page opens on **Why it failed**.
- Every alert channel set up on **System → Alerts** gets a "build failed"
  message (see [Alerts and mail](Docs-Administration-Alerts-And-Mail)), and
  the GitHub commit status turns red if the project posts them.
- When a later build of the branch runs again, a "fixed" alert follows.

## Reading "Why it failed"

The Previewer runs a diagnosis over the build log (patterns taken from real
Odoo 18, 19 and 20 failure logs) and lists up to five problems it recognises,
the most useful first. Each one has:

- a **label** for the kind of problem (table below);
- the error message, and **Jump to this line in the log**;
- **Where:** the module, file and line, linked to that line on GitHub at the
  exact commit that was built (also for dependency repositories);
- a **How to fix:** hint.

If nothing specific was recognised, it says so: read the **Log** and the
**Error summary** on **Details**.

| Label | Typical title | Usual cause |
| --- | --- | --- |
| Memory | Ran out of memory | The install hit **Memory per build** (2 GB by default), or the preview hit **Memory per preview** |
| Timeout | Took too long | The install ran past **Build time limit** (20 minutes by default) |
| XML | XML syntax error | A malformed XML file |
| View | Invalid view `<xmlid>` (`<model>`) | A view uses a field or attribute the model does not have |
| Reference | Reference to a record that does not exist | An `ref="…"` / external ID that is not loaded (missing `depends`, wrong spelling, file order) |
| Data file | Unknown field in a data record / Error loading a data file | A record in a data file uses a field that does not exist, or a bad value |
| Access rights | Invalid access rights file | A wrong model or group in `ir.model.access.csv` |
| Python | Python syntax error | A syntax error in a `.py` file |
| Python import | Python import failed | An import of a module or name that does not exist |
| Python package | Missing Python package | A package not declared in `external_dependencies` or `requirements.txt`, or a wrong package name |
| Dependency | Missing module dependency | A module in `depends` is not in any repository on the addons path (add the dependency repository, or use Enterprise) |
| Model | Field points to an unknown model | A relational field's comodel is not loaded |
| Database | Database ran out of lock memory / Database constraint violated | Postgres limits, or data violating a constraint |
| Start-up | Preview did not start | The installed preview did not answer `/web/login` within the start-up time limit |
| Setup | (various) | The Previewer's own checks before Odoo ran: no access to a repository, a missing dependency branch, no Enterprise source for the version, a commit that no longer exists (force-push) |
| Tests | Module tests failed | Only when the project fails builds on test failures |

Before Odoo even starts, the Previewer works out the install plan and stops
with a clear message if a module needs something that is not there, for
example:

```text
payroll_zm cannot install: it depends on hr_payroll and hr_payroll_account (Odoo Enterprise modules: set the edition to Enterprise)
```

or, when a dependency repository is missing:

```text
payroll_zm cannot install: it depends on bank_zm, which is not in the repo, its dependencies or Odoo (add the repo that provides it as a dependency)
```

> [!TIP]
> **Not your code?**
>
> **Setup** failures about access ("GitHub refused access to … with
> credential …") point at a Git credential, not at your branch: press
> **Test** on that credential on **Git credentials** with the repository
> filled in. Memory failures can be the server being busy: **Rebuild**
> once before digging.

## Ask the AI assistant

The Previewer can also ask a small AI model to explain a failure in plain
words and suggest a fix. The model runs on the Previewer's own server. It is
**off** until someone switches it on under **System → AI assistant** (see
[The System page](Docs-Administration-System#ai-assistant)). While it is
off, the build page shows nothing extra.

### How to ask

1. Open the failed build. It opens on **Why it failed**.
2. Scroll to the bottom of the tab. The **AI suggestion** box says "Ask the AI
   assistant to explain this failure and suggest a fix."
3. Press **Explain this failure**. The button spins while the model works.
   An answer takes up to a minute.
4. Read the answer. Then check it against the diagnosis above it and the
   **Log** before you change any code.

The box appears only on builds whose status is **failed**. A build that runs
with failing module tests (the **Keep the preview running and show a warning**
mode) is not failed, so it has no box.

### What the answer looks like

The model is told to answer in short Markdown under three headings: **What
went wrong**, **Where** and **How to fix it**. It is also told:

- to use only facts from the build, never inventing files, fields, methods or
  modules;
- that the fix belongs in your own code, and to start from the last line of
  your code in the traceback, when there is one;
- for a `ValidationError` or `UserError` while loading data, to quote the
  rule from the message and say how to change the data, or the code that
  creates it, so that it meets the rule;
- not to suggest checking XML syntax unless the error is an XML syntax error;
- not to write example scripts, test code or general checklists, and to show
  a snippet only for the exact change, at most 15 lines;
- if the cause is unclear, to say so and name the log line to look at.

For the failed build in the [worked example](Docs-Using-Worked-Example#4-the-build-runs),
an answer could look like this (made up, but in the shape the model is asked
for):

```markdown
## What went wrong
The form view `view_payslip_form_x` uses the field `x_bank_ref`, but the model
`hr.payslip` has no such field.

## Where
Module `payroll_zm`, file `views/hr_payslip_views.xml`, line 42.

## How to fix it
1. Check the spelling of `x_bank_ref` in the view.
2. If the field is new, define it on `hr.payslip` in a Python model of
   `payroll_zm` and make sure that file is imported.
```

The name of the model that wrote the answer shows next to **AI suggestion**.
Under every answer the page says: "Written by a small AI model from this
build's log and diagnosis. It can be wrong: check it against the log before
changing code."

### What the model sees

Only facts the build page already shows. The Previewer sends:

- the project, branch, Odoo version, edition and the 7-character commit;
- the modules from your repositories the build planned to install;
- up to five problems from the Previewer's own diagnosis (title, file and
  line, module, message and hint);
- the **Error summary**;
- when the log has a traceback through your own code (the project repository
  or its dependencies), its last six lines there, as `module/file.py:line in
  function`;
- the last 7,000 characters of the build log.

It does not send your repository's files: only the lines of code that
already appear in the log or the diagnosis reach the model. Git tokens never
appear in a build log, so they are never sent. The model is told to use only these facts and never to invent
file, field, method or module names. It can still be wrong, so treat every answer as
a suggestion.

Nothing leaves the server: the request goes to the `ollama` container next
to the Previewer. The details are in
[Architecture](Docs-How-It-Works-Architecture#the-ai-assistant-optional).

### The answer is kept

The answer is saved with the build. Everyone who opens the build later sees
the same answer, without waiting. **Ask again** replaces it with a fresh one.
If the assistant is switched off, the box and the saved answer are hidden.

### When there is no answer

| Message | What to do |
| --- | --- |
| "A build is running and needs the memory the assistant uses. Ask again when it has finished (the build page shows its progress)." | The assistant only answers while no build runs anywhere on the server. Wait for the running build to finish, then ask again |
| "The assistant is answering another question; try again in a minute." | It answers one question at a time, for the whole team |
| "No answer within 240 s; the server may be busy. Try again later." | The model did not finish in four minutes |
| "The model … is not downloaded yet (System > AI assistant > Download model)." | Someone has to press **Download model** on **System → AI assistant** |
| "Cannot reach Ollama at …" | The `ollama` service is not running. Tell a server admin |
| "The model gave an empty answer; try again." | Press the button again |

## Module test results

Every build runs the tests of the project's own modules while installing
them: Odoo runs with `--test-enable --test-tags <tags>`, where the tags are
the project's **Test tags** or, when blank, `/<module>` for each of the
project's modules being installed (for a combined preview, every part's
modules). Odoo's own tests are not run, and plain Try Odoo previews have no
tests.

Odoo exits with an error when tests fail even though every module installed.
The worker tells the two apart: a test failure is not an install failure.

### The Tests tab

A headline ("12 test(s) passed", "2 failed of 9 tests", "These modules have no
tests", "No tests ran"), counts of passed, failed, errors and skipped, and the
modules tested. Each failure shows **FAIL** or **ERROR**, the test name, the
module, the file and line linked to GitHub, the message and the
**Traceback**. Skipped tests are listed with the reason: browser tests
(tours) need Chrome inside the Odoo image and are skipped for now.

### Warn or fail

The project's **When tests fail** decides what a test failure does:

| Setting | Build | Preview | Board card |
| --- | --- | --- | --- |
| **Keep the preview running and show a warning** (default) | Running | The new build goes live; the build page says "The preview still runs" | Amber border, "✗ 2" badge |
| **Fail the build** | Failed, diagnosis "Tests" | The previous preview stays up | Red |

### Where results show

- the build's **Tests** tab and the **Module tests** line on the branch page;
- the badge on the Board card ("✓ 12", "✗ 2");
- a second GitHub commit status, `odoo-preview/<version>/tests`, when the
  project posts build results to GitHub;
- alerts when tests **start** failing on a branch, and when they pass again
  after failing (not on every failing build).
