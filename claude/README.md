# The bootcamp with Claude (plugin)

A Claude Code plugin that guides you through the bootcamp. Claude runs the
commands and checks every checkpoint. You do the browser and Hub steps, and
you predict results before you see them. Secrets never enter the
conversation.

Lab 6 has its own guide. The other labs are guided from their Markdown
files.

## Before you start

You've done the setup in [SETUP.md](../SETUP.md) and the ready check said
`READY`. Then update your clone, so it has the labs and this plugin:

```bash
cd ~/ik-bootcamp/bootcamp && git pull      # your course folder's bootcamp clone
```

## Install

In the Claude desktop app, either:

- **Upload it:** add a plugin with **Upload plugin**, and choose
  `claude/indykite-bootcamp.zip` from your bootcamp folder; or
- **Add the marketplace:** add the marketplace `bike44/ik-bootcamp`, then
  install **indykite-bootcamp** from it.

Then open a **new** Code session on your bootcamp folder (a session that was
already open won't see the plugin) and type `/start-bootcamp`.

In the `claude` terminal command, the same marketplace works:

```text
/plugin marketplace add bike44/ik-bootcamp
/plugin install indykite-bootcamp@indykite-bootcamp
```

## Use

| Say or type | What happens |
| --- | --- |
| `/start-bootcamp` | Onboarding the first time, then resume where you stopped |
| `/bootcamp-status` | Labs done, current step, your predictions compared with the results |
| `/bootcamp-cheatsheet` | The cheat sheet: people, ids, departments, invoices, ports, tokens |
| `/bootcamp-feedback` | Saves feedback to `$WORK/bootcamp-feedback.md` |

## How it keeps secrets out

- A hook blocks Claude from reading or printing `shared-tenant.env`, `.env`
  files, `secrets/`, `token-service.yaml` and captured key output.
- Claude moves values with `scripts/fill_env.py`, which prints key names
  only.
- Commands that print generated secrets (`make keys`) are redirected to a
  file first.

It's a guard rail, not a sandbox. Don't paste secrets into the chat.

## What's in here

```text
claude/
  indykite-bootcamp.zip      the plugin, ready to upload
  .claude-plugin/marketplace.json
  indykite-bootcamp/
    .claude-plugin/plugin.json
    commands/            start-bootcamp, bootcamp-status, bootcamp-cheatsheet, bootcamp-feedback
    hooks/               secret_guard.py
    skills/
      bootcamp-onboarding/        onboarding + ground-rules.md (how Claude behaves)
      bootcamp-lab-runner/        guides any lab from its Markdown file
      lab-6-intent-ibac-gateway/  the Lab 6 guide
```

The repository root also has `.claude-plugin/marketplace.json`, so
`bike44/ik-bootcamp` works as a marketplace.

The scripts it uses live in the bootcamp's `scripts/` folder, so they work
without Claude too: `fill_env.py`, `bootcamp_progress.py`, `ik.py` and
`instant_stack_provision.py`.
