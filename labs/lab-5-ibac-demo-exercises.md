# Lab 5: ibac-demo exercises

**Time:** about 50 minutes. Do the exercises in order. The stretch exercises are
optional.
**Needs:** the Lab 4 stack running, with `COMPOSE_PROFILES=erp,intent` and
`IBAC_ENABLED=false`.

**By the end you can:**

- predict, from the graph, which rows a person gets and why;
- read the audit terminal: runs, admission and capability cards, token claims;
- explain why an agent's tools differ by person (capability checks);
- tell admission refusals from data refusals, and remediate one by writing data;
- describe what turning on intent changes, and why an intent can be valid
  and still wrong.

These exercises are new. They're adapted from the demo's
`usecases/ibac/DEMO_SCRIPT.md`, but turned around: you **predict** first,
then **observe**, then **explain** from the graph. Each exercise has an
expected-result block you can open *after* you've written your prediction.

## Setup for every exercise

- Two browser windows: a normal one and a private one. That lets you be two
  people at once. Always use `http://localhost:3300`.
- A terminal following the retriever:
  `docker logs -f ibac-demo-retriever-1`
- The Hub **Data Explorer** for your **IBAC Demo** project.
- [The cheat sheet](../reference/cheatsheet.md) open (`/bootcamp-cheatsheet`): logins,
  departments, workflows, invoices. Every prediction can be answered from it.

**Reading the audit terminal** (the right-hand pane):

- The cards of one request are grouped into a **run**, under a header with
  the time, the person, the prompt and the outcome (`allowed`, `denied`,
  `attention`). The newest run is open; click a header to open an older one.
  One prompt often spans **several runs**: a new run starts at each hop, so
  scroll back through the runs that share your prompt's time.
- Each card has a **tag** (`admission`, `discovery`, `invocation`,
  `intent`, `intent check`, `data check`, `refused early`), the
  **gateway**, a badge (AUTHORIZED / NOT AUTHORIZED) and the **chain** line.
- Card tools: **token claims** reads out a hop's token (subject, the
  delegation chain as a list, first agent first, the intent, the expiry); **raw record**
  shows what the service sent; **why?** draws the graph path behind an
  admission (it shows people by Auth0 id: the cheat sheet's *Auth0 ids*
  table names them); **ask the platform now** repeats a recorded AuthZEN question.
- The filters above the pane narrow it down: free text, a service, a kind
  of record (`admission`, `capabilities`, `intent`, `data`, `tokens`) and
  `denials`.
- **Cards show decisions, never data.** A card says who called which agent
  or tool, and whether it was allowed. The gateway never sees the rows a
  tool returns. Count rows in the **App** view's answer. For the invoices,
  the ERP's log also has one line per call with the count:
  `docker logs ibac-demo-erp-mcp-1 2>&1 | grep list_invoices` (`allowed=` is
  how many ids the platform allowed, `rows=` what the database returned;
  the times are UTC). The `data check` cards that list ids appear only with
  intent on (Exercise 6).

**The Graph view** (button in the header) draws one request from its
records. **Request** shows the chain hop by hop, **Capabilities** what each
gateway let the caller see, and **Intent** the six steps of a prompt's
intent (Exercise 6). Select a node to jump to its cards. Pick the request
from the **Request** list: choose the entry that shows your prompt and
untick **Latest**, which follows the newest run (often just one later hop).
The Intent mode's status line also tells you whether IBAC is on.

> **The Graph view is a sketch; the cards are the record.** It can miss a
> hop (for the HQ weather prompt it has drawn orchestrator → weather, and on
> a rerun the orchestrator alone, while `mcp-iag` received and reported the
> hop), and it draws Token Service records as extra *token-service* boxes.
> **Capabilities** shows *TOOLS 0 permitted* when the request had no
> discovery record (the agent reused an earlier tool list): read that as
> "no tool list in this request", not "no tools allowed". When the picture
> and the cards disagree, trust the cards.

---

## Exercise 1: Same prompt, different rows (8 min)

**Concept:** Data filtering by relationship (AuthZEN `search/resource`
before the SQL runs).

1. Look at the raw database first. It hides nothing:

   ```bash
   docker exec ibac-demo-erp-db-1 psql -U erp -d erp \
     -c "SELECT external_id, customer_name, amount, status FROM invoices ORDER BY 1;"
   ```

2. **Predict** how many rows each person gets for *"Show me the invoices"*.
   Use the graph: `WORKS_IN → Department → SERVES → Customer → HAS_INVOICE`.
   The quickest way is the cheat sheet's
   [customers and invoices](../reference/cheatsheet.md#customers-and-invoices-ibac)
   table. Two other ways to read it:

   - **In the Hub**, in the *IBAC Demo* project's Data Explorer: search the
     attribute `external_id` for `support`, then `trading` (type
     `Department`). Follow each `SERVES` edge to a customer, and count that
     customer's `HAS_INVOICE` edges.
   - **In the terminal**, from the dataset you provisioned:

     ```bash
     jq -r '
       [.relationships[] | select(.type=="SERVES")      | {d: .source.external_id, c: .target.external_id}] as $serves
     | [.relationships[] | select(.type=="HAS_INVOICE") | {c: .source.external_id, i: .target.external_id}] as $inv
     | $serves | group_by(.d)[] | .[0].d as $d | [.[].c] as $cs
     | "\($d): \($cs | length) customers -> invoices \([$inv[] | select(.c as $c | $cs | index($c)) | .i] | join(", "))"' \
       $WORK/instant-stack-ibac/data/ibac/relationships.json
     ```

   Then add up the departments each person works in (shown in brackets in
   the table below, and in the graph as `WORKS_IN`).

   | Login | Your prediction | Observed |
   | --- | --- | --- |
   | Millicent (support + trading) | | |
   | Vivienne (support) | | |
   | Cookie (trading) | | |

3. Log in as each person and send **"Show me the invoices"**. Fill in the
   *Observed* column from the answer in the **App** view (the cards don't
   show rows).
4. On one of the runs, find the `erp-mcp-iag` card. Which chain reached the
   ERP? (You may also see a red `mcp-iag` card, chain `orchestrator → analyst
   → mcp`: the analyst also tries the IndyKite MCP server, which its ERP
   workflow doesn't allow. It doesn't stop the answer, though the App view
   may show a banner, *"Part of this request was not authorized… may be
   incomplete"*. Not every login gets the red card: Millicent's analyst run
   reached `mcp-iag` without one.)

<details><summary>Expected</summary>

Millicent **9**, Vivienne **6**, Cookie **3** (with `IBAC_ENABLED=false`). The chain is
`orchestrator → analyst → erp-mcp` (workflow `wf-erp-console`). The ERP
server asks AuthZEN `search/resource` which `Invoice` ids the person may
`CAN_VIEW`, then runs `SELECT … WHERE external_id = ANY(ids)`. The
database is never asked for rows the person can't see. Policy:
`staff-can-view-invoice`.
</details>

💭 Where would this pattern fit in a customer's environment? Think
of a data warehouse, a document store, or a CRM.

---

## Exercise 2: Allowed and denied, by the graph (6 min)

**Concept:** KBAC decisions and token-subject binding.

1. As **Millicent**: *"Am I allowed to retrieve a stock quote?"* Watch the
   retriever log. It loads the `authzen` and
   `ibac-authz` skills, resolves the subject with `get-self`, and sends one
   `authzen_evaluate`.
2. As **Vivienne**: *"why can't I get a stock quote?"*
3. As **Millicent**, ask about **Vivienne**: *"Can Vivienne get a stock
   quote?"* **Predict** first: will Millicent's agent tell her, and why?
   The facts: the quote rule is in the cheat sheet's
   [departments](../reference/cheatsheet.md#departments-and-workflows-ibac) table, and
   *token binding* is in its glossary (Lab 3, Part G1 showed it: the
   person's token decides who a question is about). Then turn it around: as **Vivienne**, *"Can Millicent get a stock
   quote?"* Millicent *can* (step 1). What does Vivienne's agent say?
4. In the cheat sheet's
   [departments](../reference/cheatsheet.md#departments-and-workflows-ibac) table, find the edge
   that separates them for quotes. (In the graph: the Data Explorer, search
   `username` = `millicent`, then `vivienne`.)

<details><summary>Expected</summary>

1. `true`. 2. `false`. 3. Neither agent gets a real answer, **by design**: the platform binds
every question to the logged-in person's token, so a question about anyone
else is refused. The agent may still try. It can find the other person's
Auth0 id (for example through the MCP server's resources) and send an
evaluation with it, and the platform refuses that evaluation. Then watch
what the agent says: it may report the refusal as a *no*. As Millicent:
*"Vivienne Boardroom does not have the authorization…"* (true, by luck). As
Vivienne: *"Millicent Contextsworth cannot get a stock quote. Authorization
evaluation failed."* That's wrong: Millicent can (step 1). The platform's
refusal is right; the agent's wording isn't. So the data is safe, but an
agent's summary of a refusal can mislead. The console may also word it as
*"not available on your account"*. 4. `trading
-[CAN_RETRIEVE]-> stock_quote`. Policy `person-can-retrieve-quote`:
`Person -WORKS_IN-> Department -CAN_RETRIEVE-> Quote`. Support has no such
edge.
</details>

---

## Exercise 3: Follow the chain (8 min)

**Concept:** Delegation tokens, the chain growing one hop at a time, and
one admission question per hop.

1. As **Vivienne**: *"Which documents about refunds can I disclose?"* Write down
   each gateway card in order, with its chain line.
2. Read one delegated token. On the `retriever-iag` card, open **token
   claims**: the subject (the person), the delegation chain and the expiry.
   (Each agent reports the token it gets. The hosted MCP server behind
   `mcp-iag` isn't one of the demo's agents, so there's no token for that
   hop.) To see the nesting itself, open **all claims**. (There's no copy
   button for the token: the card's **copy** copies the whole audit record.
   To decode it yourself, select the token text, copy it, and run
   `pbpaste | python3 $BOOTCAMP/scripts/decode_jwt.py`, which finds the JWT
   in whatever you pasted.)
   Find `sub` and the nested `act` objects, one per agent. Which agent is in
   the **outermost** `act`, and which is inside it?
3. Send *"What's the weather in London?"* and then *"Show the weather
   record for CanBank HQ."*. Compare the chains on the cards: the chain line
   of the last gateway card of each prompt. (**Graph → Request** can miss a
   hop here, so use the cards.)
4. Same data, two queries. As **Vivienne**, ask *"what policy docs can I
   access?"*. On the `mcp-iag` card, the tool is `get-internal-documents`.
   The discovery step on that card lists another one,
   `get-internal-documents-chained`, which returns the same documents.
   Compare the two:
   - In the Hub, open the knowledge queries `get-internal-documents` and
     `get-internal-documents-chained` and read their descriptions.
   - Read the `person-can-disclose-document-chained` policy.

   What does the chained query require that the plain one doesn't, and what
   exact chain? (The agents pick the plain query for a question in your own
   words. Naming the chained query in the prompt doesn't reliably reach the
   retriever, because the orchestrator rewords the request.)

   If a call to the chained query comes back **401 "invalid token"**, read
   the `WWW-Authenticate` header (`ik.py` prints it): the token is valid,
   but it's the wrong token for this policy (the chain doesn't match). It's
   not a bad signature. The Bruno `chain-guard` folder (stretch S4) shows
   the same refusal every time.

<details><summary>Expected</summary>

1. `orchestrator-iag` [orchestrator] → `retriever-iag` [orchestrator,
retriever] → `mcp-iag` [orchestrator, retriever, mcp]. 2. `sub` is
Vivienne. The outermost `act` is the retriever, the newest hop, and the
orchestrator is nested inside it: in the token, the oldest agent is the
deepest. The platform flattens that into `$ik_token.act_chain`, a list in
call order (first agent first), which is the order on the card's chain line. 3. London ends at `weather`, which is the direct
Open-Meteo call. HQ goes one hop further, to `mcp` (`get-hq-weather`, with
values filled live by external data resolvers). A different chain is a
different resource for admission, so each one needs a workflow path in the
graph (`wf2`). 4. The chained query also checks *how* the request arrived:
`$ik_token.act_chain` must be exactly `[AUTH0_SUB_ORCHESTRATOR,
AUTH0_SUB_RETRIEVER, AUTH0_SUB_MCP]`. Any other chain, even one of the same
length, is refused with `invalid_delegation_chain`. The plain query only
asks whether Vivienne may see the documents.

So in this demo the chained query adds **no protection** on its own: the
plain query returns the same documents on the same route. A deployment that
wants the chain rule would close that gap: retire the plain query, hide it
from this workflow with the capability checks (no `HAS` edge for it, as in
Exercise 4), or put the chain condition in the KBAC policy itself.
</details>

---

## Exercise 4: Capability checks: same MCP server, different tools (6 min)

**Concept:** The gateway filters `tools/list` to what the agent `HAS` for
*this* workflow (`CAN_USE` policies). A call outside that set gets `403` /
JSON-RPC `-31403`.

1. As **Millicent**: *"What is the price of META?"* Open the `discovery`
   card of `mcp-iag`. Write down the *permitted set*, and how many tools
   the server listed compared with how many the retriever got. (If the
   answer says the price can't be retrieved, that's the live quote service,
   not authorization: every card is still AUTHORIZED. Try again later.)
2. *"Show the weather record for CanBank HQ."* Open the next `discovery`
   card of `mcp-iag`. (**Graph → Capabilities** shows the same per gateway,
   with how many tools stayed hidden.)
3. MCP front door, from a terminal. You need the *IBAC Demo* project's ID
   (`gid:AAAA…`). It's not a secret. Take it from the instant-stack copy
   that provisioned the project, or in the Hub open the **IBAC Demo**
   project, then **Settings** → **ID**:

   ```bash
   PID=$(python3 $BOOTCAMP/scripts/fill_env.py $WORK/instant-stack-ibac/.env --show PROJECT_ID | sed 's/.*=//')
   echo $PID          # gid:AAAA…  (or paste it: PID='gid:…')
   curl -s http://localhost:9886/.well-known/oauth-protected-resource/mcp/v1/$PID | jq .
   curl -si -X POST http://localhost:9886/mcp/v1/$PID \
     -H 'Content-Type: application/json' -H 'Mcp-Protocol-Version: 2025-11-25' \
     -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | head -8
   curl -si http://localhost:9886/anything-else | head -1
   ```

<details><summary>Expected</summary>

1. `wf1`: *server listed 19, caller got 15*: `ciq_execute`, the four
`authzen_*` tools, and the retriever's knowledge queries. 2. `wf2`: *listed
19, caller got 2*: only `ciq_execute` and `get-hq-weather`. (The server's
total grows as the hosted server adds tools; the caller's count is what the
graph decides.) Look at the
**invocation** card: the weather agent may call the generic `ciq_execute`,
and then the card can't tell you which query ran. That's why per-query
tools are better for capability checks.
Nothing on the gateway changed. The `HAS {workflow_name}` edges of the MCP
agent differ per workflow. 3. RFC 9728 metadata with no token
(`authorization_servers` = your Auth0 issuer, `mcp_extensions` lists
`com.indykite/delegated-token`). Then a `401` whose `WWW-Authenticate`
points at that metadata, and a `404` for any other path.
</details>

💭 How would you explain capability checks to a customer who already has
an API gateway?

---

## Exercise 5: Who gets through the front door? (12 min)

**Concept:** Admission is a graph path from the **person** to a
**workflow** whose agent path equals the chain. Policy
`person-can-reach-agent`:

```cypher
MATCH (subject:Person)-[:WORKS_IN|CAN_TRIGGER*..3]->(wf:Workflow)
MATCH (wf)-[rels:INVOKES*]->(resource:Agent)
WHERE ALL(r IN rels WHERE r.workflow_name = wf.external_id AND endNode(r):Agent)
  AND [r IN rels | endNode(r).external_id] = $ik_token.act_chain
```

1. Read the condition carefully. Which relationship types can lead a person
   to a workflow? Is `IS_CUSTOMER` one of them?
2. **Predict**, for each login, whether *"Who am I? Show my profile."* is admitted, and
   whether *"Show me the invoices"* gets rows. The cheat sheet's
   [departments and workflows](../reference/cheatsheet.md#departments-and-workflows-ibac) tables
   say what each department can trigger and which chain each workflow
   has (*"Who am I?"* runs `wf1`; the invoices run `wf-erp-console`):

   | Login | Graph facts | "Who am I?…" | "Show me the invoices" |
   | --- | --- | --- | --- |
   | Marmaduke | `WORKS_IN ops`, direct `CAN_TRIGGER wf1`, customer, parent of a minor | | |
   | Cashmere | customer only (`IS_CUSTOMER cust-cashmere`) | | |
   | Preston | `WORKS_IN private` | | |

3. Observe. For every NOT AUTHORIZED card, note **which gateway** refused
   and click **why?**.

<details><summary>Expected (current dataset; check your own results)</summary>

- **Marmaduke**: "Who am I?…" is admitted (`wf1` = orchestrator → retriever →
  mcp). Invoices are refused at the **analyst** hop: his only workflow is
  `wf1`, and `ops` has no `CAN_TRIGGER` to `wf-erp-console`.
- **Cashmere** and **Preston**: refused at **orchestrator-iag**. There's no
  `WORKS_IN`/`CAN_TRIGGER` path from them to any workflow. Being a customer
  isn't a path in this policy.

Lab 6 uses a different dataset. There, the `intent-ibac` admission policy
walks `WORKS_IN|IS_CUSTOMER|CAN_TRIGGER`, and `cust-*` nodes `CAN_TRIGGER
wf-billing`, so Cookie gets into Billing *as a customer*. Same idea,
different graph model: who can reach an agent is a modelling decision, not
a product limit.

Note: the demo script (Act 6) describes customers and guardians getting
rows. If your results differ from this block, the dataset has changed.
Trust what you observe and explain it from the graph. That's the skill
being practised.
</details>

4. **Fix it with data.** Give Marmaduke the ERP workflows, using the
   Capture API and your app agent credential:

   ```bash
   WHO='auth0|69c4129b0ba356c7db9f91ab'   # Marmaduke
   edges=$(jq -nc --arg who "$WHO" '{relationships: [("wf-erp","wf-erp-analyst","wf-erp-console") | {source: {type: "Person", external_id: $who}, target: {type: "Workflow", external_id: .}, type: "CAN_TRIGGER", properties: []}]}')
   (
     cd $HUB/a2a/ibac-demo && set -a && . ./.env && set +a
     curl -s -X POST "$INDYKITE_BASE_URL/capture/v1/relationships" \
       -H "Content-Type: application/json" -H "X-IK-ClientKey: $APP_AGENT_CREDENTIALS_TOKEN" -d "$edges" | jq .
   )
   ```

   A product's *grant access* button would write exactly these edges.

   **Predict** before Marmaduke asks again: how many invoices will he see,
   and which? The three edges only decide which workflows he may start
   (getting through the gateways), not which rows come back. The rows are
   still decided by the three invoice policies from Lab 3, Part D (staff,
   customer, guardian). For Marmaduke's facts, use the cheat sheet: his row
   in the cast table (where he works, his customer record, his children)
   and the [customers and invoices](../reference/cheatsheet.md#customers-and-invoices-ibac)
   table.

   Wait about 30 seconds (`IAG_AUTHZEN_CACHE_TTL`) and ask again as
   Marmaduke. Count his invoices in the **App** view's answer: the green
   cards show that the calls were allowed, not the rows.

5. Remove the edges again: the same `$edges`, posted to
   `/capture/v1/relationships/delete` (inside the same kind of `( … )`
   block). Wait about 30 seconds and ask once more: he's refused at
   `analyst-iag` again, and **why?** on that card shows no path.

**Checkpoint ✅**: You changed a decision twice by writing data, with no
restart.

<details><summary>Expected</summary>

**2** invoices: `inv-cb-005` is his own (`customer-own-invoice`), and
`inv-cb-006` is his minor son Berengar's
(`guardian-can-view-dependent-invoice`). Two policies add to one result.
None come from the staff policy: `ops` serves no one.
</details>

---

## Exercise 6: Turn on intent (10 min)

**Concept:** IBAC at the entry gateway and at an MCP gateway.

1. Switch it on:

   ```bash
   python3 $BOOTCAMP/scripts/fill_env.py .env --set IBAC_ENABLED=true     # in a2a/ibac-demo
   docker compose up -d --wait
   ```

   The console reads the setting too (for the Graph view), so it's
   recreated and you need to log in again. No card says whether IBAC is on:
   check **Graph → Intent**'s status line, or
   `curl -s http://localhost:3300/api/ibac/status`.

   > Auth0 still remembers the last person who logged in, so the console
   > may take you straight back to them (the last one from Exercise 5)
   > without asking for a password. Click **Logout**, which signs you out of
   > Auth0 too, and log in as Vivienne. If Auth0 shows **Authorize App**,
   > click **Accept** (Lab 4, Step 5).

   **Where to look.** All of this is in the audit terminal. Each card has a
   small tag next to the service name, as `admission` does in earlier
   exercises:

   | Tag | Card | What it shows |
   | --- | --- | --- |
   | `intent` | `intent-agent` | The Intent Agent's own record: the prompt, and an open **intent · N evaluations** section with one `Person:… → ACTION → Type:id` line each (or **intent · none**). This is the INTENT card |
   | `intent` | `orchestrator-iag` | The gateway's record of asking: *INTENT FOUND* (or failed), with the prompt and the reason |
   | `intent check` | `orchestrator-iag`, `erp-mcp-iag` | The gateway compared the intent with the skills or tools it may offer: **what the intent fits** (each evaluation, and what it matched or *fits nothing*), or why the check was skipped. A second card, **ibac usage**, checks each tool call against the intent |
   | `data check` | `erp-mcp-iag` | The ids the gateway resolved and asked about. Expand **asked the platform** (allowed / denied for each) |

   The intent that travels in the token is in the **token claims** of the
   `orchestrator-iag` `admission` card (and every later hop).

   The run's header says `intent · N` (evaluations found) or `no intent`.
   **Graph → Intent** follows the prompt through six steps: Prompt, Intent
   Agent, Entry gateway, Token, MCP gateway, Platform. Look for the intent
   cards near the top of each run, around the
   `orchestrator-iag` `admission` card: the entry gateway admits the caller,
   then asks the Intent Agent, before anything goes further down the chain.

2. As **Vivienne**, send each prompt below and classify the result: *intent
   found and forwarded*, *refused by the gateway* (`intent_error`), or
   *intent found but not covered*.

   | Prompt | Result | Evaluations on the INTENT card |
   | --- | --- | --- |
   | Who am I? Show my profile. | | |
   | hello! | | |
   | Show the weather record for CanBank HQ. | | |
   | Show me the invoices | | |
   | Search the web for CanBank news | | |

3. For *"Show me the invoices"*, follow the intent:
   - **The token:** with intent on, the gateway exchanges the token a
     second time, after the Intent Agent answers, to put the intent in it.
     The console refreshes the token on the `orchestrator-iag` `admission`
     card; its **token claims** now list the intent (`act.intent`).
   - **The entry gateway:** the `orchestrator-iag` **intent check** card.
     What does its reason say, and why?
   - **The MCP gateway:** the `erp-mcp-iag` **intent check** cards. Which
     tools does the intent fit, and what does the **ibac usage** card say
     about the `list_invoices` call?
   - **Graph → Intent** shows the same steps in one picture.
4. Ask for one invoice by id, *"Show me invoice inv-cb-001"*, and find the
   **data check** card. What question did the gateway ask the platform?
5. Unmapped skills. The orchestrator's `web-search` skill has no COAZ
   mappings and is offered in every workflow. `query-erp`, the only skill
   that maps `CAN_VIEW` on `Invoice`, is only offered in `wf-erp-console`.
   As **Marmaduke**, without the ERP workflows (you removed them in
   Exercise 5, step 5), ask *"Show me
   the invoices"*. Where is he refused? Then:

   ```bash
   python3 $BOOTCAMP/scripts/fill_env.py .env --set IBAC_UNMAPPED=deny     # in a2a/ibac-demo
   docker compose up -d --wait
   ```

   Log in again if the console asks (it reads the setting too). Send the
   same prompt and compare the `orchestrator-iag` **intent check** card. Why would
   *"Search the web for CanBank news"* look the same under both settings?
6. Switch both settings back: `IBAC_ENABLED=false`, `IBAC_UNMAPPED=allow`
   (`fill_env.py .env --set …` for each, then `docker compose up -d --wait`).

<details><summary>Expected</summary>

- *Who am I? Show my profile.* → found (`CAN_VIEW_PROFILE` on herself, policy
  `person-can-view-profile`). The Intent Agent is an LLM: in one test run it
  answered `WHOAMI` instead. Run a prompt twice and compare.
- *hello!* → refused by the gateway. The orchestrator never sees it.
- *HQ weather* → found: `CAN_READ` on `Weather`, with no id but a filter
  `resource.location == 'CanBank HQ'`. In one test run it gave an id
  instead, `canbank_hq`, which no node has (the node is `hq_weather`). The
  answer came back anyway: the retriever read the weather through
  `ciq_execute`, a tool IBAC skips because it has no COAZ mapping (see
  below).
- *invoices* → found, but watch the action: it varies from run to run.
  The Intent Agent may choose the staff action `CAN_VIEW`, and Vivienne gets
  her **6** rows as with IBAC off. Or it may choose `VIEW_INVOICE` (the
  customer's *own* invoices: *Customer sees own invoice* since Lab 3's
  tidy-up; *Views invoice* if you skipped it): that passes every check, the
  ERP answers with it, and she gets **no rows** (*"No invoices were
  found"*). Both happened in testing. An intent can be valid and still not
  what the person meant: it narrows the request, and a too-narrow one
  returns nothing. Send the prompt twice and compare the INTENT cards. The
  fix belongs in the policy vocabulary: two read actions on the same
  resource, one of them customers-only, invite the wrong pick.
- *web search* → no policy vocabulary, so it's refused.

The Intent Agent can only express what the project's KBAC policies can
decide. *"Search the web…"* has no intent at all, so the gateway answers
before it compares anything with the skills, under either setting.

Step 3: the `orchestrator-iag` intent check says *IBAC was skipped: the
skill web-search has no mapping*. With `IBAC_UNMAPPED=allow`, the unmapped
`web-search` skill (offered in every workflow) fits every intent, so the
entry gateway forwards without matching a real skill. The real check
happens at `erp-mcp-iag`: the intent fits `list_invoices` and `get_invoice`,
and the **ibac usage** card shows the `list_invoices` call matched as a
search (`intent_match_search`): no id, so the intent's own evaluation
decides the rows.

Step 4: look at the action on the INTENT card; again, it varies. The usage
card says `intent_match_authzen_required`, and the **data check** asks the
platform about that action on `Invoice inv-cb-001`. With `CAN_VIEW`:
*Vivienne → CAN_VIEW → Invoice inv-cb-001*, **allowed** (support serves
Bambi). With `VIEW_INVOICE`: **denied**, because that's the customer's
own-invoice action and Vivienne isn't Bambi: right for the intent the agent
extracted, wrong for what Vivienne meant. Click **ask the platform now** on
the card to repeat the question; then ask yourself which component you'd
fix: the prompt, the Intent Agent, or the policy vocabulary.

MCP gateway checks: `mcp-iag` now runs IBAC too. For the profile prompt its
**intent check** says the intent fits `get-self`; for HQ weather it fits
`get-hq-weather`. Tools with no COAZ mapping (`ciq_execute`, the `authzen_*`
tools, `get-decisions`, `store-decision`) are *skipped*. In testing the
retriever answered HQ weather through `ciq_execute`, so the intent fitted
one tool and the call went through another that IBAC doesn't check.

Step 5: with `allow`, the unmapped `web-search` skill covers Marmaduke's
`CAN_VIEW Invoice` intent, so `orchestrator-iag` forwards the message and
he's refused one hop later, at `analyst-iag` admission. With `deny`, only
mapped skills count, and none of the skills he may use in `wf1` maps that
intent, so `orchestrator-iag` refuses it at once (*intent not covered*,
**what the intent fits**: *fits nothing*). `deny` moves the refusal to the
front door. The web-search prompt has no intent at all, so the setting
never comes into play.
</details>

💭 What's the trade-off of `IBAC_ENABLED=true` (one LLM round trip per
prompt, a refused prompt never reaches an agent)? When would you
recommend it to a customer?

---

## Stretch exercises

**S1. A new person logs in.** All 26 graph people exist in the shared
tenant, so you can log in as **Tokenina Contextsworth**
(`tokenina@contextsworth.com`, age 11, Millicent's daughter, customer
`cust-tokenina`). Predict what she can do, then check (her row in the cheat sheet's cast
table). Then, as Millicent: *"Show my family"*. Who will it list? (The
[households](../reference/cheatsheet.md#households-and-managers-ibac) table.)

<details><summary>Expected</summary>

Tokenina is refused at `orchestrator-iag` for every prompt, even *"Who am
I? Show my profile."*. Like Cashmere in Exercise 5, she's only a customer:
no `WORKS_IN` or `CAN_TRIGGER` path to a workflow, so admission stops her
before any agent runs. Being in the graph and being able to log in isn't
the same as being allowed to use the agents. Millicent's *"Show my family"*
works and lists Percival (her husband) and Tokenina: the family
relationships are read on Millicent's behalf.
</details>

**S2. Read the agent card twice.**
`curl -s http://localhost:9881/.well-known/agent-card.json | jq .` shows no
skills. Now ask again as a person:

```bash
TOKEN=$(python3 $BOOTCAMP/scripts/person_token.py millicent --audience ibac-console)
curl -s -H "Authorization: Bearer $TOKEN" http://localhost:9881/.well-known/agent-card.json | jq '.skills[].id'
```

Repeat as Vivienne. Why do the skills differ? (Hint: the `CAN_USE` capability
policies and the `HAS {workflow_name}` edges.)

**S3. Token reuse.**
`docker logs ibac-demo-auth0-bridge-1 2>&1 | grep "token caller"`. Send
three prompts. Why are there no new lines? How does this protect the shared
tenant's M2M quota?

**S4. Bruno.** Open `bruno/ibac-demo` in [Bruno](https://www.usebruno.com/).
Set its environment from your `.env`, and run the `chain-guard` and
`wf4-parallel-mcp` folders. Which requests would a security reviewer care
about most?

**S5. Design exercise (no code).** Pick one of your customers. Sketch, in
[arrows.app](https://arrows.app) or on paper:

- the people and agents,
- one workflow (agent chain),
- the edges that admit a person, and
- one KBAC policy for a sensitive resource.

Bring it to the follow-up session.

## Wrap-up

```bash
docker compose down     # frees port 3300 for Lab 6
```

Exercise 6 switched intent on for one demo. Lab 6 goes deeper: a fleet of
agents, each gateway comparing the intent with its skills' COAZ mappings,
and what happens on a second hop.

### Review questions

1. Name every place in a three-hop prompt where the platform is asked a
   question, and what each question is.
2. What's the difference between `admission`, `discovery`, `invocation` and
   `intent` records?
3. Why does the ERP still need to filter rows if the gateway already
   admitted the request?
4. A customer asks: "Can the agent leak data to a person who asks for
   someone else's records?" Answer using Exercises 1, 2 and 5.
