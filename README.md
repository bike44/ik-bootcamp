# IndyKite Bootcamp: Securing AI Agents with the Agent Gateway

A self-paced, hands-on course. An instructor kicks it off with a short live intro
(about 10 minutes). After that, learners work through the labs at their own
pace, guided by Claude.

Everything here is built on the public
[IndyKite Developer Hub](https://developer.indykite.com) and the
[`indykite/developer-hub`](https://github.com/indykite/developer-hub) repo.

## Start here, on the day

You've done the [setup](SETUP.md) and your ready check said `READY`. Then:

1. **Update your clone**, so it has the labs and the Claude plugin. In your
   course folder:

   ```bash
   cd bootcamp && git pull
   ```

2. **Install the plugin** in the Claude desktop app: **Upload plugin**, then
   choose `claude/indykite-bootcamp.zip` from your bootcamp folder. (Or add
   the marketplace `bike44/ik-bootcamp` and install **indykite-bootcamp**.)
3. **Open a new Code session** on your bootcamp folder. A session that was
   already open won't see the plugin.
4. **Type `/start-bootcamp`.** Claude checks your setup and starts you at
   Lab 3.

**Tested with:** `developer-hub` commit
[`2f343f2`](https://github.com/indykite/developer-hub/commit/2f343f2e7e1179fdbd7cf4bf04ab587f095fbe53)
(2026-12-10, *feat: update demos with latest docker images*), which runs the
Agent Gateway and Token Service 2.124.3. `developer-hub` changes often (a
newer commit already moves the images on), so use this one.
`/start-bootcamp` puts your clone on it, on a local branch called
`bootcamp`. To do it yourself, from your course folder:

```bash
git -C developer-hub fetch --quiet origin
git -C developer-hub checkout -B bootcamp 2f343f2e7e1179fdbd7cf4bf04ab587f095fbe53
```

Keep the [cheat sheet](reference/cheatsheet.md) open (`/bootcamp-cheatsheet`
in Claude): every prediction in the labs can be answered from it.

**When you finish**, or when the session ends: send your instructor `bootcamp-feedback.md` from your course folder, the
same way you sent `ready-check.txt`.
`/bootcamp-feedback` adds to it as you go, it holds no secrets, and nothing
is sent automatically. No file? A few lines in a message work too.

## What you will be able to do

By the end you can:

- Stand up an IndyKite environment and explain the Identity Knowledge Graph
  (IKG), KBAC, ContX IQ and AuthZEN.
- Explain how people and AI agents get identities from an external IdP
  (Auth0), and how the IndyKite Token Service turns those into a
  **delegation chain** (`sub` = the person, `act` = the agents).
- Run a fleet of agents behind the **IndyKite Agent Gateway (IAG)**, and
  read its admission, capability and intent decisions in the audit trail.
- Explain **Intent-Based Access Control (IBAC)**: how the Intent Agent turns
  a prompt into AuthZEN evaluations, and how the gateway checks that intent
  against what an agent says it can do (`x-coaz-mappings`).
- Change authorization by changing **data** (graph edges), with no gateway
  restart.

## Course map

| # | Module | Format | Time (approx.) |
| --- | --- | --- | --- |
| – | [Setup](SETUP.md): tools, [your IndyKite Sandbox](SANDBOX.md), [your Auth0 tenant](AUTH0.md), the ready check | Before the day | ✅ done |
| 0 | [Lab 0: Workstation setup and pre-flight checks](labs/lab-0-workstation.md) | Covered by the setup | ✅ done |
| 1 | [Lab 1: IndyKite Sandbox](labs/lab-1-sandbox.md) | Covered by the setup | ✅ done |
| 2 | [Lab 2: Your Auth0 tenant (people and agents)](labs/lab-2-auth0.md) | Covered by the setup; worth a read for how the tokens work | ✅ done |
| – | Instructor intro | Live | 10 min |
| 3 | [Lab 3: Fundamentals: the graph decides](labs/lab-3-fundamentals.md) | Self-paced | 1 h 40 min |
| 4 | [Lab 4: ibac-demo setup](labs/lab-4-ibac-demo-setup.md) | Self-paced | 25 min |
| 5 | [Lab 5: ibac-demo exercises](labs/lab-5-ibac-demo-exercises.md) | Self-paced | 50 min |
| 6 | [Lab 6: Intent + IBAC at the Agent Gateway](labs/lab-6-intent-ibac-gateway.md) | Self-paced | 55 min |
| – | [Cheat sheet: cast, departments, invoices, ports, tokens](reference/cheatsheet.md) | Reference | – |
| – | [Troubleshooting](reference/troubleshooting.md) | Reference | – |
| – | [Course check](reference/course-check.md) | End of course | 15 min |
| – | [The bootcamp with Claude (plugin)](claude/README.md) | How the guide works | – |
| – | [Appendix: the IndyKite agent skills for Claude](reference/working-with-claude.md) | Optional | 15 min setup |

**Two projects per Sandbox.** An IndyKite Sandbox organization holds two
projects at a time, and the course uses both: **IBAC Demo** (made in Lab 3,
used in Labs 3–5) and **Intent Agent + IBAC Demo** (Lab 6). If you made
the optional music project in Lab 1, delete it before Lab 3.

Labs 4–5 (ibac-demo) and Lab 6 (intent-ibac-gateway) both use port `3300`
for their console. Run them **one at a time**: `docker compose down` in
`a2a/ibac-demo` before you start Lab 6.

The order builds up. Lab 3 teaches the platform with no agents and no LLM:
applications, app agents and their permissions, the Capture API (with
property metadata), KBAC policies, AuthZEN, ContX IQ for reading and
writing (including live data references), token introspection and
delegation tokens, all with deterministic answers. Labs 4–5 put those
pieces behind real agents (delegation chains, admission, capability checks,
data filtering), with intent as the last exercise. Lab 6 goes deeper into
intent: COAZ mappings, the fleet and second hops.

Every lab starts with **By the end you can…** and ends with review
questions (answers folded). The [course check](reference/course-check.md)
at the end covers the whole bootcamp.

## What the setup gave you

Your **course folder** (`$WORK`, for example `~/ik-bootcamp`) holds:

```text
~/ik-bootcamp/
  bootcamp/               this repository ($BOOTCAMP)
  developer-hub/          the demos and datasets ($HUB)
  shared-tenant.env       your Auth0 tenant's values (the labs use this name)
  secrets/indykite.env    your Sandbox values and your Gemini key
  ready-check.txt         the ready check's summary, without secrets
```

- **Your Auth0 tenant** ([AUTH0.md](AUTH0.md)) holds every demo **person**
  (Millicent, Vivienne, Cookie, …) as an Auth0 user, with the exact user
  ids the datasets expect; every **agent** as a Machine-to-Machine
  application (one per gateway); the APIs (audiences) the demos use:
  `ibac-people`, `ibac-console`, `ibac-agents`, `intent_agent`; and one
  **Console** web application used by both demos. Every person logs in with
  their email and the `DEMO_PASSWORD` you chose.
- **Your IndyKite Sandbox** ([SANDBOX.md](SANDBOX.md)) is your own
  organization. The labs create its two projects.

Nothing is shared between learners: your tenant, your graph, your policies
and your Token Service signing key are yours alone.

## Folder layout

```text
bootcamp/
  README.md                      this file
  SETUP.md, SANDBOX.md, AUTH0.md the setup before the day
  CLAUDE.md                      how Claude behaves in this folder
  labs/
    lab-0-workstation.md         } covered by the setup
    lab-1-sandbox.md             }
    lab-2-auth0.md               }
    lab-3-fundamentals.md
    lab-4-ibac-demo-setup.md
    lab-5-ibac-demo-exercises.md
    lab-6-intent-ibac-gateway.md
  reference/
    cheatsheet.md                people, ids, departments, invoices, policies, ports, tokens
    troubleshooting.md
    course-check.md              end-of-course check (answers folded)
    working-with-claude.md       optional: IndyKite agent skills for Claude
  claude/                        the Claude plugin that guides the labs
    indykite-bootcamp.zip        the plugin, ready to upload
  .claude-plugin/                lets bike44/ik-bootcamp work as a plugin marketplace
  templates/lab3/                the JSON request bodies Lab 3 sends with ik.py
  scripts/
    env.sh                       sets WORK, HUB and BOOTCAMP (source it in every terminal)
    ready_check.sh               the before-the-day check
    setup_auth0.py, verify_auth0.py, make_password.py   your Auth0 tenant (AUTH0.md)
    install_profile.sh           optional: put the course variables in your shell profile
    fill_env.py                  copy values between .env files without printing them
    ik.py                        call AuthZEN / ContX IQ / Capture / the config API (Lab 3)
    person_token.py              a demo person's access token in the terminal (PKCE login)
    decode_jwt.py                pretty-print a JWT's claims (finds it in any pasted text)
    usernames.py                 a lower-case `username` for each Person (Labs 3 and 6)
    stock_quote_resolver.py      point the stock-quote resolver at the course's quote service, not Yahoo (Lab 3)
    gen_token_service_key.py     Token Service keys for ibac-demo
    instant_stack_provision.py   instant-stack "Provision everything" from the command line
    instant_stack_reset_config.py  delete a copy's project configuration so instant-stack can recreate it
    bootcamp_progress.py         where you are in the bootcamp (used by the Claude plugin)
    preflight.sh                 checks the workstation
```

## Conventions

- **Shell:** the commands are written for **zsh** (the macOS default) and
  also run in bash. Paste a block as it is; when a block defines a helper
  (such as `ik` in Lab 3), run it in every new terminal.
- `$WORK` is your course folder (default `~/ik-bootcamp`): secrets, copies
  and generated keys.
- `$HUB` is your clone of `indykite/developer-hub`.
- `$BOOTCAMP` is this folder.
- **python3 or uv.** The helper scripts only need Python's standard
  library, so every `python3 $BOOTCAMP/…` command also runs as
  `uv run $BOOTCAMP/…`. The labs show only the `python3` version. Two
  commands are different with uv, and those show both, under
  `# or with uv:` as comment lines (copy them and remove the leading `# `):
  the instant-stack `flask run`, because uv doesn't read its Pipfile, and
  Lab 3's key helper, which needs `cryptography`.

- **Checkpoint ✅** marks a point where you should see a specific result
  before you continue. If you don't see it, go to
  [troubleshooting](reference/troubleshooting.md).
- **Think 💭** questions have no single right answer. Use them in the
  follow-up session.
- Never commit a `.env`, `token-service.yaml`, `shared-tenant.env` or
  anything in `secrets/`. Keep them out of screenshots too.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
