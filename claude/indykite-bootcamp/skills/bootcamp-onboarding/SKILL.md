---
name: bootcamp-onboarding
description: Start or resume the IndyKite bootcamp. Use when the learner says "start the bootcamp", "resume the bootcamp", runs /start-bootcamp, or asks where they are in the bootcamp.
---

# IndyKite bootcamp: onboarding and resume

Read `ground-rules.md` in this folder first and follow it for the whole
session.

## Find the progress file

Run:

```bash
python3 <bootcamp_dir>/scripts/bootcamp_progress.py show
```

If you don't know `bootcamp_dir` yet, use `$BOOTCAMP` if it's set, otherwise find it. Look for a folder containing
`labs/` and `scripts/bootcamp_progress.py`: check the current directory, `$WORK/bootcamp`, and
`~/projects/*/bootcamp`. If you still can't find it, ask 👉 where the
bootcamp folder is.

If you find the clone (it has `SETUP.md` and `scripts/env.sh`) but no
`labs/`, it's the setup-only copy from before the day: run `git pull` in it
(tell the learner first), then carry on.

- **Progress exists with `current_lab`:** recap in one line where they
  stopped, then continue that lab at `current_step`. Use the lab's skill if
  there is one (`lab-6-intent-ibac-gateway`), otherwise `bootcamp-lab-runner`.
- **Progress exists, no `current_lab`:** show which labs are done and suggest
  the next one. 👉 Ask which to do.
- **No progress:** onboard (below).

## Onboard (first run only)

Do these in order, one at a time.

1. **Welcome.** Two or three sentences: what the bootcamp is (securing AI
   agents with the IndyKite Agent Gateway), and how this works (you run
   commands and check results; they do the browser steps and the predicting).
   Mention they can say "bootcamp feedback" at any time.
2. **Course folder.** `$WORK` is `echo $WORK`, or `~/ik-bootcamp` if that's
   empty. Call it the *course folder*, as SETUP.md does: the folder that
   holds the `bootcamp` clone, `developer-hub`, and their tenant and secrets
   files. Never call it the working folder: the desktop app uses that name
   for the session's folder, which is usually the `bootcamp` clone inside it.
   Create it if needed. If
   `$WORK/developer-hub` doesn't exist, clone
   `https://github.com/indykite/developer-hub.git` into it. Then put it on
   the commit the course was tested with: the **Tested with** line in the
   bootcamp `README.md` names it. With `<hub>` as in step 3:
   - `git -C <hub> rev-parse HEAD` already gives that commit: nothing to do.
   - Otherwise, if `git -C <hub> status --porcelain --untracked-files=no`
     is empty, tell the learner in one line, then run
     `git -C <hub> fetch --quiet origin && git -C <hub> checkout -B bootcamp <commit>`.
   - If it isn't empty (they've changed files in `developer-hub`), show
     them which files and 👉 ask before you touch it.
3. **Record the paths:**
   `bootcamp_progress.py init --bootcamp-dir <bootcamp_dir> --hub <hub>`, where `<hub>`
   is `$HUB` if it's set, otherwise `$WORK/developer-hub`.
4. **Secrets files.** Check that these exist (`test -f`, never read them):
   - `$WORK/shared-tenant.env`, saved by the setup script in `AUTH0.md`
     (the learner's own Auth0 tenant; the file keeps its old name).
   - `$WORK/secrets/indykite.env`, from `SANDBOX.md`. It holds
     `URL_ENDPOINTS`, `ORGANIZATION_ID` and `SA_TOKEN`, plus the
     `GEMINI_API_KEY` the ready check stored.

   If one is missing, tell them exactly where to put it, and that they
   should create or edit it **themselves**, not paste values into the chat.
   `SETUP.md` (with `SANDBOX.md` and `AUTH0.md`) explains how to make them,
   and its ready check confirms both.
5. **Pre-flight.** Run
   `bash <bootcamp_dir>/scripts/preflight.sh $WORK/shared-tenant.env`
   and go through any FAIL with them (Lab 0 and the troubleshooting page
   have the fixes).
6. **Pick a lab.** Show the course map from the bootcamp `README.md` (a
   short table: lab, what it covers, time). Labs 0–2 are covered by the
   setup (`SETUP.md`, `SANDBOX.md`, `AUTH0.md`): count them as done
   (`bootcamp_progress.py done lab-0`, and so on) unless the learner says
   their ready check wasn't READY. 👉 Ask where to start. The default is
   Lab 3.

## Commands to mention once

- `/bootcamp-status`: where you are.
- `/bootcamp-cheatsheet`: the cheat sheet (the cast and their ids,
  invoices, ports, tokens, AuthZEN requests). Give its full path once so
  they can keep it open.
- `/bootcamp-feedback`: tell us what to improve.
