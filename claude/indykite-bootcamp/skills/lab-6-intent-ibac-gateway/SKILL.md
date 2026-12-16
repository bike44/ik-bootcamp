---
name: lab-6-intent-ibac-gateway
description: Guide the learner through bootcamp Lab 6, Intent + IBAC at the IndyKite Agent Gateway (a2a/intent-ibac-gateway). Use when the learner starts or resumes Lab 6, or asks to run the intent-ibac-gateway demo in the bootcamp.
---

# Lab 6: Intent + IBAC at the Agent Gateway

Follow `../bootcamp-onboarding/ground-rules.md` throughout. The learner's
guide is `<bootcamp_dir>/labs/lab-6-intent-ibac-gateway.md`: read it first.
This skill adds what that guide can't: who does what, how to verify, and
where to stop.

## Paths used below

| Name | Path |
| --- | --- |
| `$BC` | `bootcamp_dir` from the progress file |
| `$HUB` | `hub` from the progress file |
| `$DEMO` | `$HUB/a2a/intent-ibac-gateway` |
| `$IS` | `$WORK/instant-stack-intent-ibac` |
| `$FILL` | `python3 $BC/scripts/fill_env.py` |
| `$PROG` | `python3 $BC/scripts/bootcamp_progress.py` |

Set these in your own shell commands. Use them in what you show the learner.

## Start

1. `$PROG show`. On resume, jump to `current_step`.
2. Show the overview: steps A–H below (with B2, the Hub tour), about 2–3 hours. Say the payoff in one
   sentence: by the end they will have changed an authorization decision by
   writing one graph edge.
3. Check the prerequisites without reading secrets:
   - `test -f $WORK/shared-tenant.env`
   - `$FILL $WORK/secrets/indykite.env --require URL_ENDPOINTS,ORGANIZATION_ID,SA_TOKEN,GEMINI_API_KEY`
   - port 3300 is free (`lsof -iTCP:3300 -sTCP:LISTEN` returns nothing). If
     ibac-demo is running, stop it with `docker compose down` in its folder.

   If something is missing, stop and help them fix it (Lab 1 for the
   IndyKite values).

## A. Configure the demo

`$PROG step lab-6 A`

1. ```bash
   cd $DEMO && [ -f .env ] || cp .example.env .env
   $FILL .env --profile intent-ibac-gateway --from $WORK/shared-tenant.env --from $WORK/secrets/indykite.env
   ```
   Expect `0 missing`. Explain in two sentences what just went in: the
   tenant, six gateway identities (M2M apps), the Intent Agent's
   introspection client, the console login, Gemini and the IndyKite region.
2. Apple Silicon (`uname -m` = `arm64`): the gateway image is amd64-only.
   Before Part C's pull, add `platform: linux/amd64` under `iag-base:` in
   `$DEMO/iag-base-docker.yaml` (the lab's Part C step 1 has a one-line
   command), and confirm it with `grep -A1 '^  iag-base:' iag-base-docker.yaml`.
   Don't change `docker-compose.yaml`.
3. ```bash
   make images
   make keys > $WORK/intent-ibac-keys.out 2>&1; chmod 600 $WORK/intent-ibac-keys.out
   $FILL .env --keys TOKEN_SERVICE_CLIENT_SECRET,AUDIT_WEBHOOK_API_KEY --from $WORK/intent-ibac-keys.out
   ```
   If `make keys` refuses because the files exist, they're from an earlier
   run. Only use `--force` if instant-stack has **not** been provisioned
   yet. Otherwise the public key in the project would no longer match.
4. **Checkpoint ✅**: `ls -l token-service/token-service.yaml audit-config.yaml`
   shows both files, and `$FILL .env --require TOKEN_SERVICE_CLIENT_SECRET,AUDIT_WEBHOOK_API_KEY`
   passes. Don't open `token-service.yaml`: it holds the private key.
5. 👉 Ask the lab's question: *why does the platform need the Token
   Service's public key, but never the private one?* Discuss briefly. The
   answer: the platform only verifies delegation tokens; only the Token
   Service signs them.

## B. Provision the IndyKite project

`$PROG step lab-6 B`

1. ```bash
   [ -d $IS ] || cp -r $HUB/instant-stack $IS
   cd $IS && [ -f .env ] || cp .env.example .env
   $FILL .env --profile instant-stack-intent-ibac --from $WORK/shared-tenant.env --from $WORK/secrets/indykite.env
   $FILL .env --keys TOKEN_SERVICE_PUBLIC_JWK --from $WORK/intent-ibac-keys.out --set DATASET=intent-ibac
   ```
   Expect `0 missing` both times.
   Region: if `$FILL $WORK/secrets/indykite.env --show URL_ENDPOINTS`
   is the US endpoint, run
   `sed -i.bak 's/"region": "europe-west1"/"region": "us-east1"/' $IS/data/intent-ibac/manifest.json`
   and confirm with `grep '"region"'`. The dataset defaults to `europe-west1`.
   Then add the usernames (first names in lower case, for Data Explorer
   searches): `python3 $BC/scripts/usernames.py --in-place $IS/data/intent-ibac/nodes.json`.
2. Start instant-stack **in the background**:
   `cd $IS && pipenv install && pipenv run flask run --port 5000`. If the
   learner uses uv rather than pipenv:
   `cd $IS && uv run --no-project --python 3.14 --with-requirements $BC/scripts/flask-apps-requirements.txt flask run --port 5000`.
   Wait until `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:5000/` returns 200.
   On macOS, port 5000 may already be used by AirPlay Receiver. If so, use
   `--port 5055` and pass `--url http://127.0.0.1:5055` below.
3. ```bash
   python3 $BC/scripts/instant_stack_provision.py
   ```
   This takes several minutes: the project's graph must become ACTIVE before
   the app agent is created. Tell the learner that while they wait. A good
   moment: 👉 ask them to open the Hub and find the new project, **Intent
   Agent + IBAC Demo**, as soon as it appears.
4. ```bash
   $FILL $DEMO/.env --from $IS/.env --map APP_TOKEN=APP_AGENT_CREDENTIALS_TOKEN
   $FILL $IS/.env --require PROJECT_ID,APP_TOKEN
   ```
5. Wait 60 seconds (the data schema is saved at most once a minute). Use the
   time to explain what was provisioned: six `Agent` nodes whose
   `external_id` is `<client_id>@clients`, workflows, skills, the admission
   policy `person-can-reach-agent`, and two Token Introspects. Read
   `$HUB/instant-stack/data/intent-ibac/manifest.json` (`token_introspect`,
   `kbac`) to point at them.
6. **Checkpoint ✅**: 👉 the learner confirms that the project's Data
   Explorer in the Hub shows `Agent` nodes ending in `@clients`.
   👉 The learner also searches `username` = `harshvardhan` and finds the
   trader. If nothing is found, the usernames weren't in the dataset when it
   was provisioned: run `python3 $BC/scripts/usernames.py $IS/data/intent-ibac/nodes.json > $WORK/usernames-intent-ibac.json`
   and `python3 $BC/scripts/ik.py /capture/v1/nodes @$WORK/usernames-intent-ibac.json --env $IS/.env --quiet`.
7. Stop instant-stack: it's no longer needed for this lab. Keep the folder.

## B2. Tour the Hub

`$PROG step lab-6 B2`

The learner tours the **Intent Agent + IBAC Demo** project in the Hub (Part
B2 of the lab). Take the four rows one at a time: say what to open, then 👉
ask what they notice. Add one sentence tying it to what comes next:
admission (`person-can-reach-agent`), whoami (the Token Introspects), and
the Intent Agent's vocabulary (`ReadAuthZConfigs`, `ReadDataSchema`).
Confirm the details from `$HUB/instant-stack/data/intent-ibac/manifest.json`.

## C. Run the stack

`$PROG step lab-6 C`

1. ```bash
   cd $DEMO && make up
   ```
   **Checkpoint ✅**: every service is `healthy`. If not, see
   troubleshooting ("A gateway stays unhealthy") and `docker compose logs --tail 80 <service>`.
2. ```bash
   curl -s http://127.0.0.1:9901/.well-known/agent-card.json | jq '{name, skills, ext: .capabilities.extensions}'
   ```
   Point out: no skills without a token, and the delegated token extension.
3. Browser: have the learner open **http://localhost:3300** (`localhost`, not
   `127.0.0.1`: the Auth0 callback must match). 👉 Do the status dots look
   green, and does **IBAC fleet** show six cards?

## D. One prompt, end to end

`$PROG step lab-6 D`

1. Browser: log in as **Harshvardhan Malhotra** (`harshvardhan@malhotra.com`
   with the `DEMO_PASSWORD` they chose for their tenant; you don't need to
   know it). In the **Playground**, through the **Trading Desk**, send:
   *What is the price of the quote stock_quote?*
2. Walk the ten steps from the lab's table, one or two at a time. 👉 Ask
   what they see for each, and explain it. Check the gateway's side yourself:
   `docker compose logs --since 10m iag-trading-desk | tail -40`. Look for
   the admission decision and the intent.
3. Delegation token: the stand-in agent echoes the *decoded claims* of the
   `X-IK-Token` it received, under `received.x_ik_token` in its reply. There's
   no raw token to paste. 👉 Ask them to read out the claims. Walk through
   `iss`, `aud` (`intent-ibac-agents`), `sub` (Harshvardhan), `act.sub` (the
   Trading Desk's `@clients` subject; compare with
   `$FILL $WORK/shared-tenant.env --show AUTH0_SUB_TRADING_DESK`),
   `act.intent` and `exp - iat`.
   The console truncates long claims. For the full values, run the lab's
   `person_token.py` + `curl` to `http://127.0.0.1:9901/` (the learner logs
   in as Harshvardhan in the browser), and show `.result.metadata.received`.
4. **Checkpoint ✅**: the reply came back with all ten steps ticked.
5. If they find the prompt odd: `stock_quote` is the only `Quote` node's
   `external_id` (CanBank's share, symbol `CANB`). Have them try *"What is
   the price of CANB?"*: the same intent shape, still forwarded, but the
   decision step says DENY, because no `Quote` node has id `CANB`. Use that
   to make the point that graph identifiers are the authorization
   vocabulary.

## E. Comparison cases: predict first

`$PROG step lab-6 E`

Run E1–E5 from the lab one at a time. For each case:

1. Give the login, agent and prompt, and point to the facts: the cheat
   sheet's *Lab 6: who reaches which agent* table. Don't give the expected
   result.
2. 👉 Ask for their prediction (allowed or refused, and at which step).
   Record it: `$PROG record lab-6 E1-prediction "<their words>"`.
3. They run it in the browser and tell you what happened. Check the
   gateway's log for that agent (`iag-trading-desk`, `iag-billing`,
   `iag-support-desk`).
4. Compare with their prediction, then explain from the graph: name the
   edge, or the missing edge, that decides it, from the cheat sheet's Lab 6
   table. (To show it in the data, grep
   `$HUB/instant-stack/data/intent-ibac/relationships.json` for the
   person's subject.) Record the result: `$PROG record lab-6 E1-result "..."`.

Facts to ground your explanations (from the dataset):
- Percival `WORKS_IN support`; `trading -CAN_TRIGGER-> wf-trading-desk`.
  Support doesn't have that edge.
- Millicent works in support **and** trading.
- Cookie is a customer only: `cust-cookie -CAN_TRIGGER-> wf-billing`. The
  admission policy here walks `WORKS_IN|IS_CUSTOMER|CAN_TRIGGER`.
- E4 is admitted, then refused, because no skill's `x-coaz-mappings` covers
  `CAN_DISCLOSE Document`. Admission and intent are separate questions.
- E5: no intent, so the gateway answers itself and the agent never runs.

After E5, 👉 ask the lab's "think" question about E4: which component made
each decision?

## F. COAZ mappings decide coverage

`$PROG step lab-6 F`

1. ```bash
   cd $DEMO && cp console/data/fleet.json $WORK/fleet.json.bak
   ```
   Show the learner the `quote-lookup` skill's `x-coaz-mappings` (use `jq`
   on `console/data/fleet.json`; it isn't secret).
2. 👉 Ask them to predict what happens to the Part D prompt if `GET_PRICE`
   is removed from that COAZ mapping. Record it.
3. Remove `{"name": "GET_PRICE"}` from that skill's `action` list with a
   small python edit, keeping `CAN_RETRIEVE`. Then restart:
   `make down && make up` (use this after every change in Part F; in testing,
   `make up` alone didn't pick up the changes).
4. They resend the Part D prompt as Harshvardhan. Expect admission
   AUTHORIZED, then a `403` because the intent isn't covered. Compare with
   the prediction. Check the Intent step says `GET_PRICE`: the Intent Agent
   sometimes picks `CAN_RETRIEVE`, which the skill still maps, so the
   message is forwarded. If so, have them send it again.
5. Restore: `cp $WORK/fleet.json.bak console/data/fleet.json`, and
   run `make down && make up` again.
6. Unmapped skills. 👉 Ask them to predict first: *the Weather card has no
   COAZ mappings. What happens to the stock_quote prompt sent to Weather under
   `allow`, and under `deny`?* Point out that the console's
   "no mapping" buttons change only the preview. The gateways read
   `IAG_IBAC_UNMAPPED` from `.env`.
   - With `allow`: as Harshvardhan, the Part D prompt sent to Weather is
     forwarded (KBAC alone decides).
   - `$FILL .env --set IAG_IBAC_UNMAPPED=deny`, then
     `make down && make up`. Confirm with
     `docker inspect $(docker compose ps -q iag-weather) --format '{{range .Config.Env}}{{println .}}{{end}}' | grep UNMAPPED`
     (the image has no shell tools; always keep the `grep`, because the full
     env holds client secrets). Click **deny** in the console's *no mapping* switch so
     the preview matches, and resend: *A refusal by design*, **Declared by · Trading Desk Agent**.
     The green ALLOW decision card is the platform's answer to the intent, which
     the console shows whatever the gateway did; the verdict is in *this gateway did*.
   - Ask why *"What's the weather like?"* looks the same both ways (there's
     no weather vocabulary, so there's no intent, and the gateway answers
     before the COAZ mapping check).
   - Set it back to `allow`, run `make down && make up`, and click **allow** in the console.

## G. Authorization is data

`$PROG step lab-6 G`

1. 👉 Ask: *what single change to the graph would let Percival in at the
   Trading Desk?* Let them think. Then show the answer: a `CAN_TRIGGER` edge
   to `wf-trading-desk`.
2. Write the edge. Sourcing `.env` keeps the token out of the output:
   ```bash
   ( cd $DEMO && set -a && . ./.env && set +a   # subshell: keep .env out of the shell
   curl -s -X POST "$INDYKITE_BASE_URL/capture/v1/relationships" \
     -H "Content-Type: application/json" -H "X-IK-ClientKey: $APP_AGENT_CREDENTIALS_TOKEN" \
     -d '{"relationships":[{"source":{"type":"Person","external_id":"auth0|6aee627c0299bcfe815aba43"},"target":{"type":"Workflow","external_id":"wf-trading-desk"},"type":"CAN_TRIGGER","properties":[]}]}' | jq . )
   ```
3. Wait 30 seconds (the AuthZEN cache), then they send E1 again as Percival.
   **Checkpoint ✅**: admission is now AUTHORIZED, and no gateway was
   restarted.
4. 👉 Ask: *is Percival now allowed to `GET_PRICE` on the quote?* Have them
   look at the console's decision step. Expect DENY: quotes need
   `WORKS_IN → Department -CAN_RETRIEVE-> Quote`. This is the key lesson:
   reaching an agent isn't the same as being allowed the data.
5. Revoke the edge. Same payload, posted to
   `/capture/v1/relationships/delete`, without `"properties"`.

## H. Stretch (offer it, don't push)

👉 Ask if they want the stretch tasks: the no-token `401`, the second hop
via the Support Desk with the **send through the other gateways** button
(IBAC section, panel *Compare across the fleet*), and finding
`INTENT_FOUND` and `IBAC_DISCOVERY` in the console's audit feed
(`curl -s 'http://localhost:3300/api/audit/recent?limit=200'`; the gateways
send audit records to the console's webhook, not to their logs). Follow the
lab's Part H (H1–H3).

## Wrap-up

1. `cd $DEMO && make down`. This stops the stack and frees port 3300.
2. Ask the four review questions from the lab one at a time. Keep it
   conversational.
3. `$PROG done lab-6`. Give a two-line recap: their predictions compared with
   the results, from `$PROG show`.
4. This is the last lab: congratulate them. 👉 Ask whether there's anything
   they'd like to add to their feedback, and record it as `/bootcamp-feedback`
   does. Then give the full path of `$WORK/bootcamp-feedback.md` and ask them
   to send it to their instructor, the same way they sent `ready-check.txt`.
   Nothing is sent automatically.
