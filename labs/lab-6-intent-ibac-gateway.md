# Lab 6: Intent + IBAC at the Agent Gateway

**Time:** about 55 min (plus 15 for the stretch part H)
**Source:** [Tutorial: Intent-Based Access Control at the gateway](https://developer.indykite.com/tutorials/tutorial-intent-ibac-gateway)
· repo `a2a/intent-ibac-gateway` (its README has more detail than this lab)
**Keep open:** the cheat sheet's [Lab 6 section](../reference/cheatsheet.md#lab-6-who-reaches-which-agent-intent-ibac)
(who works where, who reaches which agent, what each skill covers) and its
[Tokens](../reference/cheatsheet.md#tokens) table. `/bootcamp-cheatsheet` opens it.

## Goal

Run six agents, each behind its own Agent Gateway with IBAC switched on.
Then follow one prompt through all ten steps the console shows, and prove
four things for yourself:

1. Admission is decided by the **graph**.
2. Intent is a **separate** question from admission.
3. A skill's COAZ mappings (`x-coaz-mappings` on the agent card; COAZ is
   short for coarse authorization) decide which intents an agent can serve.
4. Changing an **edge** changes the decision, with no restart.

**By the end you can:**

- trace one prompt from login to the agent: introspection, exchange,
  admission, intent, coverage, forward;
- explain why admission and intent are separate checks, with an example of
  each failing alone;
- change what an agent can serve by editing its card's COAZ mappings;
- explain what `IAG_IBAC_UNMAPPED=allow|deny` does to an agent without mappings;
- read the gateways' audit records outside the console.

## Architecture

```text
browser ──Auth0 (aud ibac-people)──▶ console :3300
console ──Bearer person token──▶ iag-<agent> :9901-9906
   iag: introspect (auth0-bridge) → exchange (token-service :8302) → whoami → admission (AuthZEN)
        → intent (intent-agent → Gemini) → intent vs skills (x-coaz-mappings) → forward with X-IK-Token
   agent-<agent> (stand-in: echoes what it received)
```

| Agent | Gateway port | Skills |
| --- | --- | --- |
| Trading Desk | 9901 | `quote-lookup`, `core-banking` |
| Customer Support | 9902 | `policy-library`, `customer-360`, `case-decisions` |
| Billing | 9903 | `my-invoices`, `my-accounts` |
| People Directory | 9904 | `org-chart` |
| Workflow Runner | 9905 | `run-workflow` |
| Weather | 9906 | `forecast` (no COAZ mappings) |

**The four tokens.** Every request in this lab uses all four. Part D shows
them on screen, and review question 1 asks for them.

| Token | Issued by | `aud` | `sub` | Where it goes |
| --- | --- | --- | --- | --- |
| The person's login | Auth0 | `ibac-people` | the person (`auth0\|…`) | Console → gateway, as `Authorization`. The gateway accepts only this audience and doesn't pass it on to the agent |
| The gateway's own token | Auth0 (client credentials) | `ibac-agents` | the gateway (`<client_id>@clients`) | Gateway → Token Service: the actor in the token exchange |
| The gateway's token for the Intent Agent | Auth0 (client credentials) | `intent_agent` | the gateway (`<client_id>@clients`) | Gateway → Intent Agent |
| The delegation token | Token Service | `intent-ibac-agents` | the person | Gateway → agent, as `X-IK-Token`: the agent in `act`, the intent in `act.intent`. Valid for 5 minutes |

## How it differs from Labs 4–5

| | Labs 4–5: ibac-demo | Lab 6: intent-ibac-gateway |
| --- | --- | --- |
| Agents | LLM agents that call each other and MCP servers | Six stand-ins (echo), so every result is predictable |
| Chain | Up to 3 hops: orchestrator → retriever → mcp | 1–2 hops |
| Person token audience | `ibac-console` | `ibac-people` |
| `Authorization` forwarded to the agent | Yes (`correct_audience`) | No (`none`): the agent only sees the delegation token |
| Who can reach an agent (admission) | A path through `WORKS_IN` or `CAN_TRIGGER` only: a customer is refused at the first gateway (Lab 5, Exercise 5) | Also through `IS_CUSTOMER`: every customer record `CAN_TRIGGER`s `wf-billing`, so customers reach the Billing agent |
| Intent | One switch, the last exercise | On everywhere: every gateway asks the Intent Agent and compares the intent with its skills' COAZ mappings |

> **Before you start:** stop ibac-demo with `docker compose down` in
> `a2a/ibac-demo`. Both consoles use port 3300.

## Part A: Configure (7 min)

### A1. The demo's `.env`

`fill_env.py` copies values from your secrets files into a `.env`. It prints
key **names** only, never values, so it's safe to run with someone watching
your screen.

Add your Gemini key to your secrets file once, if it isn't there yet:

```bash
echo "GEMINI_API_KEY=<your key>" >> $WORK/secrets/indykite.env
```

Then fill the demo's `.env`:

```bash
cd $HUB/a2a/intent-ibac-gateway
cp -n .example.env .env     # -n: never overwrite a .env you've already filled
python3 $BOOTCAMP/scripts/fill_env.py .env --profile intent-ibac-gateway \
  --from $WORK/shared-tenant.env --from $WORK/secrets/indykite.env
sed -i '' -E '/^(AGENT_GATEWAY|TOKEN_SERVICE|INTENT_AGENT)_IMAGE=/d' .env   # Linux: sed -i -E …
```

The `sed` is a safety net: it removes any image lines that are switched on
in `.env`. At the tested commit (the README's **Tested with** line),
`.example.env` has none, so the compose file's own pins apply: the same
2.124.3 Agent Gateway and Token Service images you pulled during Lab 3 and
use in Labs 4–5.

**Checkpoint ✅**: it ends with `0 missing`. If a key is missing, add it to
the file named in the message and run the command again.

What it filled:

| `.env` key | From |
| --- | --- |
| `AUTH0_DOMAIN` | `shared-tenant.env` |
| `TRADING_DESK_`, `SUPPORT_DESK_`, `BILLING_`, `PEOPLE_DIRECTORY_`, `WORKFLOW_RUNNER_`, `WEATHER_` `IDP_CLIENT_ID` / `_SECRET` | `shared-tenant.env`: the six gateway identities |
| `INTENT_INTROSPECT_CLIENT_ID` / `_SECRET` | `shared-tenant.env`: the Intent Agent's client |
| `CONSOLE_IDP_CLIENT_ID` / `_SECRET` | `shared-tenant.env`: the console login |
| `INDYKITE_BASE_URL` | `URL_ENDPOINTS` in `secrets/indykite.env` |
| `GEMINI_API_KEY` | `secrets/indykite.env` |

`APP_AGENT_CREDENTIALS_TOKEN`, `TOKEN_SERVICE_CLIENT_SECRET` and
`AUDIT_WEBHOOK_API_KEY` come later, in A2 and B.

> **Apple Silicon (M1–M4):** you'll add one file before pulling the images
> (Part C, step 1).

### A2. Build and generate keys

```bash
make images                                   # console, stand-in agent, auth0-bridge
make keys > $WORK/intent-ibac-keys.out 2>&1          # writes token-service.yaml + audit-config.yaml
chmod 600 $WORK/intent-ibac-keys.out
python3 $BOOTCAMP/scripts/fill_env.py .env --keys TOKEN_SERVICE_CLIENT_SECRET,AUDIT_WEBHOOK_API_KEY --from $WORK/intent-ibac-keys.out
```

`make keys` generates the Token Service's signing key, and prints three
values. They're saved in `intent-ibac-keys.out`:

- `TOKEN_SERVICE_CLIENT_SECRET`: what the gateways present to the Token
  Service. It went into this demo's `.env` just now.
- `AUDIT_WEBHOOK_API_KEY`: what the services present to the console's audit
  webhook. Also in `.env` now.
- `TOKEN_SERVICE_PUBLIC_JWK`: the **public** half of the signing key. It goes
  into **instant-stack's** `.env` in Part B.

**Checkpoint ✅**: `token-service/token-service.yaml` and `audit-config.yaml`
exist, and `python3 $BOOTCAMP/scripts/fill_env.py .env --require TOKEN_SERVICE_CLIENT_SECRET,AUDIT_WEBHOOK_API_KEY`
passes.

> 💭 Why does the *platform* need the Token Service's **public** key, but
> never the private one?

## Part B: Provision your project (8 min, including the 1-minute wait)

Use a **separate copy** of instant-stack for each dataset. It records ids in
its `.env` and skips anything already recorded.

```bash
cp -r $HUB/instant-stack $WORK/instant-stack-intent-ibac
cd $WORK/instant-stack-intent-ibac
cp .env.example .env
```

The dataset creates its project in `europe-west1`. For a US Sandbox
(`us.api.indykite.com`), switch it to a US region before provisioning:

```bash
sed -i.bak 's/"region": "europe-west1"/"region": "us-east1"/' data/intent-ibac/manifest.json
grep '"region"' data/intent-ibac/manifest.json     # expect "us-east1"
```

Give each person a `username` (their first name in lower case) so you can
find them in the Data Explorer, as in Lab 3:

```bash
python3 $BOOTCAMP/scripts/usernames.py --in-place data/intent-ibac/nodes.json
```

> The region is used once, when **Provision everything** creates the
> project, and the app reads it when it starts. Run the `sed` (and the
> usernames line) before you start the app. A project already created in `europe-west1` stays there:
> delete it in the Hub and provision again to move it.

Fill instant-stack's `.env`:

```bash
python3 $BOOTCAMP/scripts/fill_env.py .env --profile instant-stack-intent-ibac \
  --from $WORK/shared-tenant.env --from $WORK/secrets/indykite.env
python3 $BOOTCAMP/scripts/fill_env.py .env --keys TOKEN_SERVICE_PUBLIC_JWK --from $WORK/intent-ibac-keys.out --set DATASET=intent-ibac
```

**Checkpoint ✅**: both end with `0 missing`. That's your `SA_TOKEN`,
`URL_ENDPOINTS` and `ORGANIZATION_ID`, the `AUTH0_ISSUER` (trailing slash
included), the six `AUTH0_SUB_*` agent subjects, the Token Service's public
key, and the dataset name.

Then:

```bash
pipenv install && pipenv run flask run

# or with uv:
# uv run --no-project --python 3.14 --with-requirements $BOOTCAMP/scripts/flask-apps-requirements.txt flask run
```

1. Open `http://127.0.0.1:5000` and run **Provision everything**. Expect a
   few minutes: the project's graph has to become ACTIVE before the app
   agent is created. (Prefer the terminal? In a second terminal, run
   `python3 $BOOTCAMP/scripts/instant_stack_provision.py`. It's the same
   button.)
2. Copy the new app agent credential into the demo's `.env`:

   ```bash
   python3 $BOOTCAMP/scripts/fill_env.py $HUB/a2a/intent-ibac-gateway/.env --from $WORK/instant-stack-intent-ibac/.env \
     --map APP_TOKEN=APP_AGENT_CREDENTIALS_TOKEN
   ```

3. **Wait one minute.** The data schema the Intent Agent reads is saved at
   most once a minute.

**Checkpoint ✅**: In the Hub, your org has a new project, **Intent Agent +
IBAC Demo**. In its **Data Explorer**, search with the attribute `external_id` (for a person:
`username`) and each value below:

| Value | Type | What proves it worked |
| --- | --- | --- |
| Your Trading Desk agent: the value of `python3 $BOOTCAMP/scripts/fill_env.py $WORK/shared-tenant.env --show AUTH0_SUB_TRADING_DESK` | `Agent` | It exists. The Auth0 subject from your `.env` made it into the graph |
| `wf-trading-desk` | `Workflow` | `trading -CAN_TRIGGER->` it, and it `INVOKES` your Trading Desk agent |
| `millicent` (attribute `username`) | `Person` | Millicent. She `WORKS_IN` both `support` and `trading` |
| `stock_quote` | `Quote` | The resource behind the Part D prompt |

Counts, if the Data Explorer shows them: 14 `Person` nodes and 13 `Agent`
nodes. Six agents end in `@clients`: yours. The other seven
(`indykiteagent…`) come from an older demo and aren't used here.

Search the attribute `username` for `harshvardhan`: you should find
Harshvardhan Malhotra, the trader. (Nothing found? You provisioned before
adding the usernames: run `python3 $BOOTCAMP/scripts/usernames.py $WORK/instant-stack-intent-ibac/data/intent-ibac/nodes.json > $WORK/usernames-intent-ibac.json`, then
`python3 $BOOTCAMP/scripts/ik.py /capture/v1/nodes @$WORK/usernames-intent-ibac.json --env $WORK/instant-stack-intent-ibac/.env`.)

> If you change any `AUTH0_SUB_*`, `AUTH0_ISSUER` or `TOKEN_SERVICE_PUBLIC_JWK`
> value *after* provisioning, the graph and introspects are stale. Fix them
> in the Hub, or provision again into a fresh copy.

## Part B2: Tour the Hub (4 min)

Now that the demo data is loaded, find each of these in the **Intent Agent +
IBAC Demo** project. Write down one thing you notice about each:

| Find | What to notice |
| --- | --- |
| **Data Explorer** | `Person` nodes are identities whose `external_id` is the Auth0 subject (`auth0\|…`). `Agent` nodes end in `@clients`. Follow `Department -CAN_TRIGGER-> Workflow -INVOKES-> Agent` for the Trading Desk. |
| **Authorization policies (KBAC)** | Open `person-can-reach-agent`: subject `Person`, action `CAN_TRIGGER`, resource `Agent`, and a Cypher condition that compares the workflow's agents with `$ik_token.act_chain`. Compare its first line with Lab 5's: this one also walks `IS_CUSTOMER`. Then open `person-can-use-skill`. |
| **Token Introspect** | Two configs: `auth0-people` (the Auth0 issuer, audience `ibac-people`, maps to `Person`) and `token-service-intent-ibac` (the Token Service's issuer, validated offline with your public key). This is how the platform trusts both tokens. |
| **Application agent → API permissions** | `Authorization`, `Capture`, `ContXIQ`, `ReadAuthZConfigs`, `ReadDataSchema`, `Audit`. Which two does the Intent Agent need, and why? |

You'll use this project again in Parts E and G, to explain decisions from the
graph.

## Part C: Run (5 min)

**Step 1: Apple Silicon (M1–M4) only.** The Agent Gateway image is `linux/amd64` only. Without this step, the pull
fails with *no matching manifest for linux/arm64*. All six gateways inherit
their settings from the `iag-base` service in `iag-base-docker.yaml`, so add
the platform there, once:

```yaml
services:
  iag-base:
    platform: linux/amd64      # <- add this line
```

Or let a command add it (running it twice is safe):

```bash
cd $HUB/a2a/intent-ibac-gateway
python3 -c "import pathlib; p=pathlib.Path('iag-base-docker.yaml'); s=p.read_text(); 'platform: linux/amd64' in s or p.write_text(s.replace('  iag-base:\\n', '  iag-base:\\n    platform: linux/amd64\\n', 1))"
grep -A1 '^  iag-base:' iag-base-docker.yaml     # expect: platform: linux/amd64
```

The Token Service already declares its platform in `docker-compose.yaml`, so
that file doesn't change. Skip this step on Intel Macs and Linux/amd64.

**Step 2: start the stack.**

```bash
cd $HUB/a2a/intent-ibac-gateway
make up
```

`make up` pulls the IndyKite and Redis images it doesn't have yet, uses the
images `make images` built, and waits until every service reports healthy.

**Checkpoint ✅**: `make up` finishes without an error. If it stops on an
unhealthy service, see troubleshooting.

```bash
curl -s http://127.0.0.1:9901/.well-known/agent-card.json | jq '{name, interfaces: .supportedInterfaces, skills, ext: .capabilities.extensions}'
```

Without a token, the card lists **no skills**. Note the delegated token
extension.

Open **http://localhost:3300**. Use `localhost`, not `127.0.0.1`, or the
Auth0 callback won't match.

- The status dots at the bottom of the left rail are green.
- **IBAC fleet** shows six cards.
- **Vocabulary** lists the Person policies. This is the Intent Agent's
  whole vocabulary.

## Part D: One prompt, end to end (8 min)

Log in as **Harshvardhan Malhotra** (`harshvardhan@malhotra.com`,
`DEMO_PASSWORD`). In the **Playground**, send this through the **Trading
Desk**:

> What is the price of the quote stock_quote?

Why such an odd prompt? `stock_quote` is the `external_id` of the graph's only
`Quote` node, which is CanBank's own share (`symbol: CANB`). Authorization
decisions are about **graph nodes**, so the prompt names the node.

Find each of these on screen and write down what you see:

The console shows ten steps across the top of the result. Find each and
write down what you see:

| Step | What to find |
| --- | --- |
| Login | Harshvardhan's Auth0 token, audience `ibac-people` |
| Validate | The gateway validates the token at the bridge (signature, issuer, expiry): `active` |
| Exchange | A delegation token: Harshvardhan, `act` = the Trading Desk's `@clients` subject; exchanged **again** with the intent |
| whoami | The `Person` node resolved from the token |
| Admission | **may reach the agent** (`person-can-reach-agent`; the table below says AUTHORIZED) |
| Intent | `found · 1/1 fit`: `Person → GET_PRICE → Quote stock_quote`. The Intent Agent is an LLM and sometimes picks `CAN_RETRIEVE` instead; the `quote-lookup` skill maps both |
| Forward | To the agent with `X-IK-Token`, skill `quote-lookup` |
| Discover | The console's preview: 1 of 6 agents declares a skill for this intent |
| Confirm | The preview of a tool call on the matched skill |
| Audit | One record per call (gateway, agent, preview) |

Below it, **Through the gateway to the intent** lists every call in order
(console → gateway → bridge → Token Service → platform → Intent Agent →
agent), with the result of each.

**Checkpoint ✅**: All ten steps are ticked, the heading says *Forwarded to Trading Desk Agent: 1 evaluation extracted*, and the agent's reply has an **Authorization** row that says *not forwarded*.

The stand-in agent decodes the delegation token it received, so you don't
need to copy anything. In the agent's reply, open what it **received**:
`x_ik_token` holds the token's claims, and `authorization` should be empty.
Find:

- `iss`: the Token Service's `base_url`;
- `aud`: `intent-ibac-agents`;
- `sub`: Harshvardhan;
- `act.sub`: the Trading Desk's `@clients` subject. Compare it with
  `python3 $BOOTCAMP/scripts/fill_env.py $WORK/shared-tenant.env --show AUTH0_SUB_TRADING_DESK`;
- `act.intent`: the evaluations the gateway wrote into the token.

How long is the token valid? (`exp` − `iat`)

The console shortens long values such as `act.sub` and `act.intent`. To see
the full claims, send the same prompt to the gateway yourself, as
Harshvardhan, from the terminal. This is exactly what the console does on
your behalf:

```bash
TOKEN=$(python3 $BOOTCAMP/scripts/person_token.py harshvardhan)    # log in as Harshvardhan in the browser
curl -s http://127.0.0.1:9901/ \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"SendMessage\",\"params\":{\"message\":{\"role\":\"ROLE_USER\",\"messageId\":\"$(uuidgen)\",\"parts\":[{\"text\":\"What is the price of the quote stock_quote?\"}]}}}" \
  | jq '.result.metadata.received'
```

`x_ik_token` shows every claim in full. `authorization` is `null`: the
gateway removed Harshvardhan's Auth0 token, so the agent only ever sees the
short-lived delegation token.

**Try it with the ticker.** Send *"What is the price of CANB?"* the same
way. The intent has the same shape, `Person → GET_PRICE → Quote`, and it's
still forwarded, because skills match on types, not ids. But the decision
step says **DENY**: the resource id is now `CANB`, and no `Quote` node has
that id.

> 💭 What would you change so that a prompt naming the ticker gets the right
> answer: the prompt, the graph, or the agent? (One answer: give the `Quote`
> node a stable, meaningful `external_id` such as `CANB`. Identifiers in the
> graph are part of your authorization vocabulary.)

## Part E: Comparison cases (5 min)

Click another person in the console to log in again as them, and pick the
agent in the **through** list (Support Desk is listed as *Customer Support
Agent*). Predict each case **before** you send the prompt.

The facts are in the cheat sheet's
[Lab 6 table](../reference/cheatsheet.md#lab-6-who-reaches-which-agent-intent-ibac): who
reaches each agent (admission), and which intents each agent's skills
cover. Remember that Lab 6's admission rule isn't Lab 5's: it also follows
`IS_CUSTOMER`, so a customer can get in. The possible results: refused at
admission, admitted but refused (no skill covers the intent), forwarded to
the agent, or answered by the gateway itself.

| # | Login | Agent | Prompt | Your prediction |
| --- | --- | --- | --- | --- |
| E1 | Percival | Trading Desk | What is the price of the quote stock_quote? | |
| E2 | Millicent | Trading Desk | (same) | |
| E3 | Cookie Malhotra | Billing | Do I own the account acc_rebecca_chequing? | |
| E4 | Millicent | Support Desk | Can I disclose the document kyc_policy? | |
| E5 | anyone admitted to the Trading Desk (e.g. Millicent) | Trading Desk | hello there! | |

<details><summary>Expected</summary>

| # | Result | Why |
| --- | --- | --- |
| E1 | `403` at **admission** | Percival works in support; only trading can trigger `wf-trading-desk` |
| E2 | Admitted, forwarded | She works in trading **and** support |
| E3 | Admitted **as a customer** | `cust-cookie -CAN_TRIGGER-> wf-billing`, and Lab 6's admission policy walks `IS_CUSTOMER` |
| E4 | Admitted, then `403`: **no skill covers** the intent | Support may reach the Support Desk, but none of its skills maps `CAN_DISCLOSE` on `Document` |
| E5 | `200`, but answered **by the gateway** with `intent_error` | No intent at all; the agent is never called |

To see E1 and E3 in the graph, use the Data Explorer: find people by
`username` (for example `percival`) and follow the path, or see where it's
missing.
</details>

> 💭 E4 was admitted *and* refused. Which component made each decision, and
> what was each one looking at?

## Part F: COAZ mappings decide coverage (7 min)

> After every change in this part, to `fleet.json` or to `.env`, restart
> the whole stack with `make down && make up`.

1. Open `console/data/fleet.json` and find the Trading Desk's
   `quote-lookup` skill and its `x-coaz-mappings`.
2. Make a backup (`cp console/data/fleet.json $WORK/fleet.json.bak`). Then
   remove `{"name": "GET_PRICE"}` from that skill's `action` list. Keep
   `CAN_RETRIEVE`.
3. Restart the stack so the console, agents and gateways re-read the card:

   ```bash
   make down && make up
   ```

   Log in to the console again if it asks.

4. As Harshvardhan, send the Part D prompt again. Check the **Intent**
   step: it must say `GET_PRICE`. If the Intent Agent picked `CAN_RETRIEVE`
   this time (Part D), the skill still covers it and the message is
   forwarded, so send the prompt again.

**Checkpoint ✅**: Admission is still AUTHORIZED, but the intent
(`GET_PRICE`) is not covered, so you get `403`. Restore the backup (`cp $WORK/fleet.json.bak console/data/fleet.json`) and run `make down && make up` again.

Then try the global switch for skills without COAZ mappings. The Weather agent's
card has no `x-coaz-mappings` at all, and all staff (support and trading)
may reach it.

> ⚠️ The **no mapping: allow / deny** buttons in the console only change the
> console's *preview* of the cards. The gateways read their own setting,
> `IAG_IBAC_UNMAPPED` in `.env`, when the containers are created.

1. In the console, pick the **Weather** agent and, as Harshvardhan, send the
   Part D prompt: *"What is the price of the quote stock_quote?"*. With
   `allow` (the default), a skill without a COAZ mapping covers every intent, so
   the message is forwarded. The Weather agent receives a delegated token
   for `GET_PRICE` on a `Quote`.
2. Switch the gateways to `deny` and restart the stack:

   ```bash
   cd $HUB/a2a/intent-ibac-gateway
   python3 $BOOTCAMP/scripts/fill_env.py .env --set IAG_IBAC_UNMAPPED=deny
   make down && make up
   docker inspect $(docker compose ps -q iag-weather) \
     --format '{{range .Config.Env}}{{println .}}{{end}}' | grep UNMAPPED   # should say deny
   ```

   It prints `JARVIS_IBAC_CAPABILITIES_UNMAPPED=deny`: the gateway's own name
   for the setting that `IAG_IBAC_UNMAPPED` in `.env` fills.

3. Click **deny** under *no mapping* in the console too, so its preview
   matches the gateways. Then send the same prompt to Weather again.

**Checkpoint ✅**: the console shows *A refusal by design, not a failure*,
and **Declared by · Trading Desk Agent**. The Weather gateway refused the
message because its card declares nothing (`403`), and the console points
to the card that does.

> The green **ALLOW** card lower down is the platform's answer to the
> intent itself ("may Harshvardhan get the price of `stock_quote`?"). The
> console asks it for every intent, whatever the gateway did. Whether the
> message was forwarded is in **this gateway did**.

> 💭 Why does *"What's the weather like?"* look the same under both settings?
> The graph has no weather vocabulary, so the Intent Agent returns **no
> intent**, and the gateway answers by itself before it compares anything
> with the card. The `unmapped` setting only matters once there is an intent.
> It's easy to read this as "Weather has no mapping": the card plays no part.
> There's simply nothing to map.

Set it back: `python3 $BOOTCAMP/scripts/fill_env.py .env --set IAG_IBAC_UNMAPPED=allow`,
then `make down && make up`, and click **allow** in the console.

## Part G: Authorization is data (6 min)

Percival was refused at the Trading Desk (E1). Give him a direct
`CAN_TRIGGER` edge to the Trading Desk's workflow, using the Capture API
with your app agent credential:

```bash
(
  cd $HUB/a2a/intent-ibac-gateway && set -a && . ./.env && set +a
  PERCIVAL='auth0|6aee627c0299bcfe815aba43'

  curl -s -X POST "$INDYKITE_BASE_URL/capture/v1/relationships" \
    -H "Content-Type: application/json" -H "X-IK-ClientKey: $APP_AGENT_CREDENTIALS_TOKEN" \
    -d "{\"relationships\":[{\"source\":{\"type\":\"Person\",\"external_id\":\"$PERCIVAL\"},
         \"target\":{\"type\":\"Workflow\",\"external_id\":\"wf-trading-desk\"},
         \"type\":\"CAN_TRIGGER\",\"properties\":[]}]}" | jq .
)
```

(The parentheses keep the `.env` values out of your shell, as in Lab 2.)

Wait about 30 seconds (the gateway's AuthZEN cache, `IAG_AUTHZEN_CACHE_TTL`),
then send E1 again as Percival.

**Checkpoint ✅**: Admission is now AUTHORIZED. No gateway was restarted.

Now look closely at the console's **decision step** for that prompt. Is
Percival allowed to `GET_PRICE` on the quote? (The KBAC policy for quotes
walks `WORKS_IN → Department → CAN_RETRIEVE`, and Percival works in
support.) This is the key lesson: **reaching an agent is not the same as
being allowed the data.**

Remove the edge:

```bash
(
  cd $HUB/a2a/intent-ibac-gateway && set -a && . ./.env && set +a
  PERCIVAL='auth0|6aee627c0299bcfe815aba43'

  curl -s -X POST "$INDYKITE_BASE_URL/capture/v1/relationships/delete" \
    -H "Content-Type: application/json" -H "X-IK-ClientKey: $APP_AGENT_CREDENTIALS_TOKEN" \
    -d "{\"relationships\":[{\"source\":{\"type\":\"Person\",\"external_id\":\"$PERCIVAL\"},
         \"target\":{\"type\":\"Workflow\",\"external_id\":\"wf-trading-desk\"},\"type\":\"CAN_TRIGGER\"}]}" | jq .
)
```

## Part H: Guardrails and the second hop (stretch, 15 min)

### H1. No token, no entry

Ask the Trading Desk gateway for its card (this is public), take the
interface URL it publishes, and call it without a token:

```bash
URL=$(curl -s http://127.0.0.1:9901/.well-known/agent-card.json | jq -r '.supportedInterfaces[0].url // .url')
echo "$URL"
curl -si -X POST "$URL" -H 'Content-Type: application/json' -d '{}'; echo
```

**Checkpoint ✅**: `HTTP/1.1 401` and *Missing bearer token*. The gateway
refuses before admission, the Intent Agent or the agent are involved. (If
`$URL` uses a compose hostname such as `iag-trading-desk`, use
`http://127.0.0.1:9901/` instead.)

### H2. The second hop

1. Log in to the console as **Vivienne**, pick the **Support Desk** agent,
   and send *"Which documents in the folder cs_policy can I access?"*.
2. Scroll down the results to the **IBAC** section and find the panel
   **Compare across the fleet**. Click its button, **send through the other
   gateways** (it only appears when the prompt produced an intent).
3. Below it, each agent's card has up to two boxes:
   - **Its gateway**: the same prompt sent *directly* to that gateway, as
     Vivienne.
   - **Asked by Customer Support Agent, second hop**: the Support Desk
     agent asking that gateway on Vivienne's behalf. Only Billing and People
     Directory have this box.

**Checkpoint ✅**

| Agent | Its gateway (Vivienne directly) | Second hop (via Support Desk) |
| --- | --- | --- |
| Trading Desk | admission refused, `403` | not asked |
| Billing | admission refused, `403` | admitted, *kept no skill for this intent* |
| People Directory | admitted, intent not covered (0 of 1 fit) | admitted, *kept no skill for this intent* |
| Workflow Runner | admitted, intent not covered (0 of 1 fit) | not asked |
| Weather | **forwarded** (`200`): its `forecast` skill has no COAZ mappings, so under `allow` it covers every intent (Part F) | not asked |

**Why it matters.** Look at **Billing**. Vivienne can't reach it herself:
billing is for customers, so admission refuses her. Through the Support
Desk she gets past admission, because the gateway checks the **whole
chain** (Vivienne → Support Desk → Billing). Support Desk's workflow has an
`INVOKES` edge to Billing, and Vivienne may trigger that workflow.

That reach is still narrow. The second-hop gateway keeps only the skills
offered *in that workflow* (`HAS` edges) that also fit the intent. For
`CAN_ACCESS_FOLDER_DOCUMENT` on `Document`, nothing fits, so Billing and
People Directory return no skills and Support Desk can't hand this job to
them. Trading Desk isn't asked: the Support Desk agent is set up to ask
only Billing and People Directory (`DOWNSTREAM_GATEWAYS` in
`docker-compose.yaml`). If it did ask, admission would refuse, because
Support Desk's workflow has no `INVOKES` edge to Trading Desk.

> 💭 A chain can reach agents the person can't call directly, but only
> along paths the graph allows, and only for the skills that workflow
> offers. What would you change so that Support Desk could delegate to the
> Trading Desk? (Add `iag-trading-desk` to the Support Desk agent's
> `DOWNSTREAM_GATEWAYS`; in the graph, an `INVOKES` edge to Trading Desk in
> Support Desk's workflow and `HAS` edges for the Trading Desk skills it
> offers there.)

### H3. Read the audit records

Every gateway sends one audit record per decision to the console, not to
its log. Read the newest ones:

```bash
curl -s 'http://localhost:3300/api/audit/recent?limit=200' \
  | jq -r '.entries[] | [.seq, .source, (.record.service // "-"), (.record.action // "-"), (.record.decision // .record.outcome // "-")] | @tsv' \
  | tail -30
```

**Checkpoint ✅**: find an `INTENT` record with decision `INTENT_FOUND`, and
an `IBAC_DISCOVERY` record, both from the same `iag-…` service (the
Support Desk from H2 is a good one). Records from `intent-ibac-console` are
the console's own *preview*, not a gateway's decision, and `token-service`
records are the token exchanges. Look at one in full:

```bash
curl -s 'http://localhost:3300/api/audit/recent?limit=200' \
  | jq '[.entries[] | select(.record.action == "IBAC_DISCOVERY")] | last'
```

## Wrap-up

```bash
make down       # stops the stack and frees port 3300
```

Keep the project. You can come back to it any time with `make up`.

### Review questions

1. List the four tokens in this demo and the audience of each.
   <details><summary>Answer</summary>
   (1) The person's Auth0 access token from the console login:
   <code>ibac-people</code>. The gateways only accept tokens for this
   audience. (2) Each gateway's own Auth0 client-credentials token:
   <code>ibac-agents</code>. It's the actor token in the exchange with the
   Token Service. (3) The token a gateway presents to the Intent Agent:
   <code>intent_agent</code>. (4) The delegated token the Token Service
   issues and the agent receives in <code>X-IK-Token</code>:
   <code>intent-ibac-agents</code>, valid for 5 minutes, with the person
   in <code>sub</code> and the agent and intent in <code>act</code>.</details>
2. Which policy decides admission, and what does it compare
   `$ik_token.act_chain` with?
   <details><summary>Answer</summary><code>person-can-reach-agent</code>.
   It finds the workflows the person may start (through
   <code>WORKS_IN</code>, <code>IS_CUSTOMER</code> or
   <code>CAN_TRIGGER</code>; Lab 5's version had no
   <code>IS_CUSTOMER</code>), follows that
   workflow's <code>INVOKES</code> edges to the agent, and compares the
   agents along that path with the chain in the token. The whole chain has
   to match, which is why a second hop is checked over both agents.</details>
3. Why does the Intent Agent need `ReadAuthZConfigs` and `ReadDataSchema`
   on the app agent?
   <details><summary>Answer</summary>The intent may only use the words of
   your graph. <code>ReadAuthZConfigs</code> lets it read the active KBAC
   policies, which give it the actions (such as <code>GET_PRICE</code>) and
   which policies apply to the person. <code>ReadDataSchema</code> gives it
   the node types and property names (such as <code>Quote</code>). Without
   the first, every prompt fails with "Access policies ... unavailable";
   without the second, it can't name resources.</details>
4. In E4, would `IAG_IBAC_UNMAPPED=deny` have changed anything? Why or why
   not?
   <details><summary>Answer</summary>No. The setting only applies to skills
   that have no COAZ mappings, like Weather's. Every Support Desk skill has
   COAZ mappings, and none of them covers <code>CAN_DISCLOSE</code> on
   <code>Document</code>, so the gateway already refuses with
   <code>403</code> (intent mismatch) under either setting.</details>

## Send your feedback

This is the last lab. Send your instructor `bootcamp-feedback.md` from your
course folder, the same way you sent `ready-check.txt`. `/bootcamp-feedback`
in Claude adds to it as you go; nothing is sent automatically. No file? A
few lines in a message work too.
