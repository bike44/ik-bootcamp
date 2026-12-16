---
name: bootcamp-lab-runner
description: Guide the learner through an IndyKite bootcamp lab that has no dedicated skill (Lab 0, 1, 2, 3, 4 or 5), step by step from its Markdown file. Use when the learner starts or resumes one of those labs.
---

# Run a bootcamp lab from its Markdown file

Follow `../bootcamp-onboarding/ground-rules.md` throughout.

1. Read `bootcamp_progress.py show`, then the whole lab file:
   `<bootcamp_dir>/labs/lab-N-*.md`.
2. Split the lab into steps by its headings (Parts, Steps, Exercises). Show
   the learner a numbered overview with the lab's time estimate, then start
   at the first step (or `current_step` on resume). Record each step with
   `bootcamp_progress.py step lab-N <id>`.
3. For each step:
   - say what it does and why, in one or two sentences;
   - run the commands yourself, adapting paths to `$WORK`. Fill
     `.env` files with `<bootcamp_dir>/scripts/fill_env.py` (profiles:
     `intent-ibac-gateway`, `instant-stack-intent-ibac`, `ibac-demo`,
     `instant-stack-ibac`), never by reading or pasting secrets;
   - hand browser steps to the learner with exact instructions, then 👉 ask
     what they see;
   - verify every **Checkpoint ✅** before moving on.
4. Exercises that say **predict**: ask for the prediction first and record
   it. Open `<details>` answers only after they've observed.
5. At the end: run the lab's wrap-up commands, ask its review questions one
   at a time, then `bootcamp_progress.py done lab-N`, and suggest the next
   lab.

## Lab-specific notes

- **Lab 0:** run `preflight.sh` yourself. Docker Desktop settings and Rosetta
  are the learner's to change.
- **Lab 1:** Hub sign-up and the credential downloads are browser steps.
  The minimum is an organization plus a service account. A sandbox project
  is optional: without one, skip Part B (the music app). The Hub tour is
  in Lab 4 (after provisioning).
  Remind them the Hub offers each credential only briefly. Have them put the
  values into `$WORK/secrets/indykite.env` themselves.
- **Lab 3:** every call is deterministic, so let the learner predict each
  decision before running it. Use `<bootcamp_dir>/scripts/ik.py` for the
  AuthZEN, Capture and ContX IQ calls: it reads the credential from
  `$WORK/instant-stack-ibac/.env` and never prints it (`--sa` for the
  configuration API; `--save-credential` for new app agent credentials). The
  request bodies are in `<bootcamp_dir>/templates/lab3/`. Never run the calls
  with a credential pasted into a command, and never print
  `$WORK/lab3-reader.env`. The person-token logins
  in Part E are the learner's (browser). Part A provisions the IBAC Demo project
  (keys first; see the Lab 4 note for the command); Labs 4–5 reuse both.
  A Sandbox holds two projects: check before provisioning.
- **Lab 4:** the keys and the IBAC Demo project already exist from Lab 3;
  only check them, then fill ibac-demo's `.env`. If they
  don't, `gen_token_service_key.py` prints secrets, so redirect its
  output:
  `<py> <bootcamp_dir>/scripts/gen_token_service_key.py --auth0-domain <domain> > $WORK/ibac-demo-keys.out 2>&1`.
  For `<py>`, use `uv run` if `command -v uv` succeeds; otherwise use
  `$WORK/.venv/bin/python` (create the venv with cryptography if it's
  missing, as Lab 0 describes).
  Get `<domain>` with `fill_env.py $WORK/shared-tenant.env --show AUTH0_DOMAIN`.
  Then use `fill_env.py --from $WORK/ibac-demo-keys.out` to put
  `TOKEN_SERVICE_CLIENT_SECRET` into ibac-demo's `.env` and
  `TOKEN_SERVICE_PUBLIC_JWK` into instant-stack's `.env`. Once instant-stack
  is running, provision with `<bootcamp_dir>/scripts/instant_stack_provision.py`.
  Then move the provisioning results into ibac-demo's `.env`:
  `fill_env.py <ibac-demo>/.env --from <instant-stack>/.env --map APP_TOKEN=APP_AGENT_CREDENTIALS_TOKEN --set EXPLAIN_STAFF_QUERY_ID=explain-staff-workflow-access --set EXPLAIN_DIRECT_QUERY_ID=explain-direct-workflow-access --set 'MCP_SERVER_PATH=/mcp/v1/{PROJECT_ID}'`.
  Do the same for `MCP_SERVER_URL` and `ANALYST_MCP_SERVER_URLS`. `--show`
  prints non-secret ids such as `PROJECT_ID`.
- **Labs 3 and 4, region:** the lab tells US learners to switch the
  instant-stack copy's manifest region to `us-east1`. Check
  `URL_ENDPOINTS` with `fill_env.py --show` and do it for them before
  provisioning.
- **Lab 5:** almost every exercise is predict-first. Keep to one person and
  one prompt at a time. The audit cards show decisions (which call, allowed
  or not), never data: a gateway doesn't see the rows a tool returns. Send
  the learner to the **App** view's answer for rows, and use
  `docker logs ibac-demo-erp-mcp-1 2>&1 | grep list_invoices` for counts
  (`allowed=`, `rows=`; times in UTC). `data check` cards exist only with
  `IBAC_ENABLED=true` (Exercise 6): don't point to them before that.
