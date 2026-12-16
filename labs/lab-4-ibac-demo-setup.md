# Lab 4: ibac-demo setup

**Time:** about 25 min if the images downloaded during Lab 3 (add 20–30 min if not)
**Source:** repo `a2a/ibac-demo` (README, `usecases/ibac/DEMO_SCRIPT.md`,
`usecases/ibac/SCENARIO.md`)
**Keep open:** [the cheat sheet](../reference/cheatsheet.md) (logins, ports, tokens).
`/bootcamp-cheatsheet` opens it.

## Goal

Run the full CanBank multi-agent demo:

- **real LLM agents** (orchestrator → retriever/analyst/weather),
- the **IndyKite MCP server** behind its own gateway,
- a graph-filtered **ERP** (Postgres), and
- the **Intent Agent**.

Every hop is protected by an Agent Gateway, and the delegation chain grows
one hop at a time. Lab 5 is the exercises. This lab only gets the stack
running.

**By the end you can:**

- provision a demo project and wire its ids into the demo's `.env`;
- start the stack and tell a healthy service from one that's waiting;
- follow one request through three gateways in the audit terminal;
- find the policies, agents and workflows of the demo in the Hub.

## The stack

| Service (host port) | Role | Profile |
| --- | --- | --- |
| console `:3300` | Web UI, Auth0 login | base |
| `auth0-bridge` | RFC 7662 introspection for Auth0 | base |
| `token-service` `:9102` | Delegation tokens | base |
| `orchestrator-iag` `:9881` → orchestrator | Entry gateway (asks the Intent Agent) | base |
| `retriever-iag` `:9882` → retriever | Graph + AuthZEN via `mcp-iag` | base |
| `weather-iag` `:9884` → weather | Open-Meteo + HQ via `mcp-iag` | base |
| `analyst-iag` `:9885` → analyst | Multi-backend MCP client | base |
| `mcp-iag` `:9886` | Hosted IndyKite MCP server | base |
| `erp-mcp-iag` `:9889` → erp-mcp, erp-db | Graph-filtered invoices | `erp` |
| `intent-agent` + `intent-redis` | Intent Agent | `intent` |
| `drive-mcp-iag`, `crm-iag` | Google Drive, Salesforce | `drive`, `crm` (**optional, skip in class**) |

## Step 1: Token Service keys (1 min)

You made them in Lab 3, Part A: `token-service/token-service.yaml` in
`a2a/ibac-demo`, and two values in `$WORK/ibac-demo-keys.out`. Check they're
still there:

```bash
cd $HUB/a2a/ibac-demo
test -s token-service/token-service.yaml && echo "token-service.yaml: present"   # a check that doesn't open the file
python3 $BOOTCAMP/scripts/fill_env.py $WORK/ibac-demo-keys.out --require TOKEN_SERVICE_CLIENT_SECRET,TOKEN_SERVICE_PUBLIC_JWK   # both there; nothing printed
```

`TOKEN_SERVICE_CLIENT_SECRET` goes into ibac-demo's `.env` (Step 3) and
`TOKEN_SERVICE_PUBLIC_JWK` into instant-stack's `.env` (Step 2). Use the
**same** key you registered in the IBAC Demo project in Lab 3: don't make a
new one.

> **Skipped Lab 3, or the file is missing?** If `token-service.yaml` exists
> but `ibac-demo-keys.out` lost its values, print them again:
> `python3 $BOOTCAMP/scripts/gen_token_service_key.py --reprint > $WORK/ibac-demo-keys.out`.
> If there's no `token-service.yaml` at all, run Lab 3, Part A, step 1.

## Step 2: Check the IBAC Demo project (3 min)

You provisioned it in Lab 3, Part A, in `$WORK/instant-stack-ibac`. Labs 4–5
use that project as it is; there's nothing to provision here. (Skipped
Lab 3? Do its Part A now.)

**Checkpoint ✅**: The Hub shows **IBAC Demo** (single region, US). In its
**Data Explorer**, search with the attribute `external_id` (for a person:
`username`) and each value below:

| Value | Type | What proves it worked |
| --- | --- | --- |
| Your orchestrator agent: the value of `python3 $BOOTCAMP/scripts/fill_env.py $WORK/shared-tenant.env --show AUTH0_SUB_ORCHESTRATOR` | `Agent` | It exists, and `wf1` `INVOKES` it |
| `wf1` | `Workflow` | Follow `INVOKES` from it: `wf1` → orchestrator → retriever → mcp, your three agents |
| `millicent` (attribute `username`) | `Person` | Millicent: `WORKS_IN` `support` and `trading`, `PARENT_OF` Tokenina |
| `inv-cb-001` | `Invoice` | `cust-bambi -HAS_INVOICE->` it: one of the rows Lab 5 Exercise 1 filters |
| `hq_weather` | `Weather` | The node whose values the weather resolvers fill in live |

Counts, if the Data Explorer shows them: 26 `Person` nodes and 8 `Agent`
nodes. Two agents are placeholders, `unused-drive-mcp@clients` and
`unused-crm@clients`, for the optional profiles.

### Tour the Hub (5 min)

Now that the demo data is loaded, find each of these in the **IBAC Demo**
project. Write down one thing you notice about each:

| Find | What to notice |
| --- | --- |
| **Data Explorer** | `Person` nodes are identities whose `external_id` is the Auth0 subject (`auth0\|…`). `Agent` nodes end in `@clients`. Follow `Department -CAN_TRIGGER-> Workflow -INVOKES-> Agent` for `wf1`. |
| **Authorization policies (KBAC)** | Open `person-can-reach-agent`: subject `Person`, action `CAN_TRIGGER`, resource `Agent`, and a Cypher condition that compares the workflow's agents with `$ik_token.act_chain`. Then open `staff-can-view-invoice`. |
| **Token Introspect** | Two configs: one for the people's Auth0 tokens (audience `ibac-console`) and one for the Token Service's delegations (validated offline with your public key). This is how the platform trusts both tokens. |
| **Application agent → API permissions** | `Authorization`, `Capture`, `ContXIQ`, `ReadAuthZConfigs`, `ReadDataSchema`, `Audit`. Which two does the Intent Agent need, and why? |

You'll use this project throughout Lab 5, to explain decisions from the
graph.

## Step 3: Configure `.env` (3 min)

> The ibac-demo README now keeps one env file per use case (`.env.ibac`,
> with `.env` as a link to it) and starts with `./switch-usecase.sh ibac`.
> The bootcamp only runs the `ibac` use case, so a plain `.env` is enough
> and `docker compose` reads it as usual. (`switch-usecase.sh` refuses a
> plain `.env`; you don't need it.)

```bash
cd $HUB/a2a/ibac-demo
cp .example.env .env
IS=$WORK/instant-stack-ibac/.env
python3 $BOOTCAMP/scripts/fill_env.py $IS --show PROJECT_ID          # should look like gid:AAAA… (not a secret)
```

Set `MCP` to your region's MCP server, `https://us.mcp.indykite.com` or
`https://eu.mcp.indykite.com`. Then fill the demo's `.env` in two commands:

```bash
MCP=https://us.mcp.indykite.com

# 1. Auth0, Gemini and the IndyKite region
python3 $BOOTCAMP/scripts/fill_env.py .env --profile ibac-demo --from $WORK/shared-tenant.env --from $WORK/secrets/indykite.env
# 2. Everything from provisioning and Step 1, plus this lab's settings
python3 $BOOTCAMP/scripts/fill_env.py .env --from $IS --from $WORK/ibac-demo-keys.out \
  --keys TOKEN_SERVICE_CLIENT_SECRET \
  --map APP_TOKEN=APP_AGENT_CREDENTIALS_TOKEN \
  --set EXPLAIN_STAFF_QUERY_ID=explain-staff-workflow-access \
  --set EXPLAIN_DIRECT_QUERY_ID=explain-direct-workflow-access \
  --set "MCP_SERVER_ORIGIN=$MCP" \
  --set 'MCP_SERVER_PATH=/mcp/v1/{PROJECT_ID}' \
  --set "MCP_SERVER_URL=$MCP/mcp/v1/{PROJECT_ID}" \
  --set 'ANALYST_MCP_SERVER_URLS=indykite=http://mcp-iag:9886/mcp/v1/{PROJECT_ID},erp=http://erp-mcp-iag:9889/mcp' \
  --set "FLASK_SECRET_KEY=$(openssl rand -hex 32)" \
  --set COMPOSE_PROFILES=erp,intent --set ERP_TOOL_ENABLED=true --set IBAC_ENABLED=false
```

**Checkpoint ✅**: both end with `0 missing`, and
`python3 $BOOTCAMP/scripts/fill_env.py .env --show MCP_SERVER_PATH,ANALYST_MCP_SERVER_URLS` shows
`/mcp/v1/gid:…` with `gid:` **exactly once**. If `PROJECT_ID` had no `gid:`
prefix, put it in the path yourself.

What it set, and why:

| Key | Value |
| --- | --- |
| `INDYKITE_BASE_URL`, `AUTH0_DOMAIN`, `CHATBOT_IDP_*`, the six gateway `*_IDP_CLIENT_*`, `INTENT_INTROSPECT_*`, `GEMINI_API_KEY` | your secrets files. `DRIVE_MCP_` and `CRM_` stay empty: your tenant has no apps for those optional profiles |
| `APP_AGENT_CREDENTIALS_TOKEN` | `APP_TOKEN` from provisioning |
| `EXPLAIN_STAFF_QUERY_ID` / `EXPLAIN_DIRECT_QUERY_ID` | the two "why?" queries, by **name**: ContX IQ runs a query by its name as well as its id, and names come from the dataset, so they survive a re-provision |
| `TOKEN_SERVICE_CLIENT_SECRET` | Step 1 |
| `MCP_SERVER_ORIGIN` / `_PATH` / `_URL` | the hosted IndyKite MCP server for your project |
| `ANALYST_MCP_SERVER_URLS` | the analyst's MCP backends: IndyKite and the ERP (no Drive) |
| `FLASK_SECRET_KEY` | a fresh random value |
| `COMPOSE_PROFILES=erp,intent`, `ERP_TOOL_ENABLED=true` | turn on the ERP and the Intent Agent |
| `IBAC_ENABLED=false` | off for now: Lab 5 turns it on |

Leave everything else at its default.

## Step 4: Build and start (8 min if the images are already there; 20–30 min if not)

**Apple Silicon (M1–M4) only, first.** The Agent Gateway image is `linux/amd64` only. Without this step, the pull
fails with *no matching manifest for linux/arm64*. All eight gateways inherit
their settings from the `iag-base` service in `iag-base-docker.yaml`, so add
the platform there, once:

```yaml
services:
  iag-base:
    platform: linux/amd64      # <- add this line
```

Or let a command add it (running it twice is safe):

```bash
cd $HUB/a2a/ibac-demo
python3 -c "import pathlib; p=pathlib.Path('iag-base-docker.yaml'); s=p.read_text(); 'platform: linux/amd64' in s or p.write_text(s.replace('  iag-base:\\n', '  iag-base:\\n    platform: linux/amd64\\n', 1))"
grep -A1 '^  iag-base:' iag-base-docker.yaml     # expect: platform: linux/amd64
```

The Token Service already declares its platform in `docker-compose.yaml`, so
that file doesn't change. Skip this step on Intel Macs and Linux/amd64.

Then build and start:

```bash
make                       # chatbot, orchestrator, retriever, weather, analyst, crm, auth0-bridge
make new-erp-mcp           # the ERP MCP server
docker compose up -d --wait
```

`up` pulls the IndyKite, Postgres and Redis images it doesn't have yet, and
`--wait` returns once every service reports healthy. (ibac-demo has no
`make up`.)

**Checkpoint ✅**: The services are up and healthy, including
`erp-mcp-iag`, `erp-db` and `intent-agent`.

```bash
curl -s http://localhost:9881/.well-known/agent-card.json | jq '{name, skills, ext: .capabilities.extensions}'
curl -s http://localhost:9102/.well-known/jwks.json | jq -r '.keys[0].kid'
```

The first command reads the orchestrator gateway's agent card. Its `skills`
list is empty: without a person's token the gateway offers no skills (Lab 5's
stretch S2 reads the card again with one).

The second command prints the `kid` of the key your Token Service signs
delegation tokens with. It must match the key the platform checks them
against: the public key in your project's delegation token introspect
(*Token Service Delegations*), which provisioning took from
`TOKEN_SERVICE_PUBLIC_JWK`. Read that one from the project:

```bash
python3 $BOOTCAMP/scripts/ik.py '/configs/v1/token-introspects/{TOKEN_INTROSPECT_ID_2}' --sa --quiet \
  | jq -r '.. | .public_jwks? // empty | .[] | (fromjson? // .) | .kid'
```

Same `kid`: the platform will accept the gateways' delegation tokens.
(`fill_env.py --show` won't print `TOKEN_SERVICE_PUBLIC_JWK` itself: it hides
every value whose name looks like a key or token, public or not.)

## Step 5: Smoke test (4 min)

Open **http://localhost:3300** (`localhost`, not `127.0.0.1`). Log in as
**Vivienne** (`vivienne@boardroom.com` and the `DEMO_PASSWORD` you chose for
your tenant).

> Auth0 may then show **Authorize App** (*Console is requesting access to
> your … account*). Click **Accept**: it's your own tenant and a demo person.
> Auth0 asks this for apps on `localhost`, the first time each person logs in
> and sometimes again, for example after the console restarts.

1. Send *"Who am I?"* (or just *whoami*).
2. Watch the audit terminal. You should see:
   - an `admission` card from `orchestrator-iag` (AUTHORIZED, chain
     `orchestrator`),
   - a **token claims** section on that card: Vivienne as subject, the
     delegation chain, the expiry,
   - then `retriever-iag` (chain `orchestrator → retriever`),
   - then `mcp-iag` (chain `orchestrator → retriever → mcp`).

   The cards of one request are grouped into a **run** under a header with
   the person, the prompt and the outcome.
3. The answer names Vivienne, Customer Service Supervisor, in `support`.

**Checkpoint ✅**: Three AUTHORIZED hops and a correct answer. Click
**why?** on the first card. The graph shows
`Vivienne → support → CAN_TRIGGER → wf1`.

If it fails, see [troubleshooting](../reference/troubleshooting.md).
Typical causes: the `MCP_SERVER_PATH` format, the trailing slash on
`AUTH0_ISSUER`, or a `TOKEN_SERVICE_PUBLIC_JWK` that doesn't match.

## Stop and start

```bash
docker compose down      # stop
docker compose up -d     # start again
```

## Review questions

1. Why does Lab 4 reuse the Token Service key from Lab 3 instead of making
   a new one?
   <details><summary>Answer</summary>The project registers the key's
   <strong>public</strong> half (a token introspect). A new private key would
   sign delegation tokens the platform can't verify, and every hop after the
   first would fail.</details>
2. Which values in ibac-demo's `.env` come from provisioning, and which of
   them does re-provisioning break?
   <details><summary>Answer</summary><code>APP_AGENT_CREDENTIALS_TOKEN</code>
   (from <code>APP_TOKEN</code>) and the project id in the MCP URLs. They change
   only if the project is provisioned again from scratch: then copy them
   again (Step 3's second command) and restart the stack. A configuration
   reset keeps both. The explain queries never break: they're set by name,
   and names come from the dataset.</details>
3. In the smoke test, why does the chain grow by one agent at each gateway?
   <details><summary>Answer</summary>Each agent calls the next through that
   agent's gateway, which exchanges the incoming token at the Token Service
   and adds itself to the <code>act</code> chain.</details>
4. Why should the gateway and Token Service images be a release pair that's
   tested together, usually the same version?
   <details><summary>Answer</summary>Both depend on the delegation token
   format: the Token Service builds the nested <code>act</code> claims and,
   with intent on, an intent claim, and every gateway downstream parses
   exactly that. Two different versions work together only if that format
   didn't change between them, and nothing in the images tells you. A
   mismatch shows up as errors such as <em>cannot delegate with intent</em>.
   If you set <code>AGENT_GATEWAY_IMAGE</code> or
   <code>TOKEN_SERVICE_IMAGE</code> in <code>.env</code>, change both
   together.</details>

Continue with [Lab 5: ibac-demo exercises](lab-5-ibac-demo-exercises.md).
