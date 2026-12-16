# Lab 3: Fundamentals: the graph decides

**Time:** about 1 h 40 min, with Claude running the commands
**Source:** `instant-stack` (the `ibac` dataset), the IndyKite Config,
Capture, AuthZEN and ContX IQ APIs
**Keep open:** [the cheat sheet](../reference/cheatsheet.md): the cast, departments, invoices
and policies. Every prediction in this lab can be answered from it.
`/bootcamp-cheatsheet` opens it.

## Goal

Learn the platform the agent demos are built on, with **no agents, no
gateways and no LLM**: the applications that call it, the graph and how data
gets in, the policies, and the APIs that ask the graph questions. Every
answer in this lab is deterministic. When Labs 4–6 show you a card in a
console, you'll already have made that call yourself.

**By the end you can:**

- explain applications, app agents, app agent credentials and their API
  permissions, and show a permission being enforced;
- write nodes, relationships and properties with the Capture API, including
  property metadata (source, assurance level, verification time);
- read a KBAC policy and predict its decision for a given person and resource;
- ask AuthZEN the three kinds of question: *may they?* (evaluation), *what
  may they?* (search resource / search action) and *who may?* (search subject);
- change a decision by writing one relationship, and explain why no code or
  configuration changed;
- use ContX IQ both ways: read (egress) with a person's token, and write
  (ingress) through a policy-guarded knowledge query;
- configure a token introspect that trusts an external token, matches it to
  a node, and maps its claims to node properties;
- describe a delegation token (`sub`, `act`, the act chain) and the admission
  question a gateway asks with it;
- say which component makes which decision in an agent deployment.

## The cast and the bank

You'll use the same people as in Labs 4–6. The graph is CanBank's:

| Person | Auth0 subject (`external_id`) | In the graph |
| --- | --- | --- |
| Vivienne Boardroom | `auth0\|69c40d640ba356c7db9f8c8d` | `WORKS_IN` Customer Support |
| Millicent Contextsworth | `auth0\|69c410bfb501d3a02bd01ea2` | `WORKS_IN` Customer Support **and** Trading; `PARENT_OF` Tokenina |
| Marmaduke Doomington | `auth0\|69c4129b0ba356c7db9f91ab` | `WORKS_IN` Business Operations; a customer; `PARENT_OF` Berengar (a minor) |
| Bambi Stardust | `auth0\|69c407f3b501d3a02bd0151e` | A customer only |

And the part of the graph this lab uses:

```
Person -WORKS_IN-> Department -SERVES-> Customer -HAS_INVOICE-> Invoice
Person -IS_CUSTOMER-> Customer
Person -PARENT_OF-> Person (a child)
Person -CAN_TRIGGER-> Workflow        Department -CAN_TRIGGER-> Workflow
Workflow -INVOKES-> Agent -INVOKES-> Agent …
Department -CAN_ACCESS-> Folder -CONTAINS-> Document        Ticket -ASSIGNED_TO-> Department
```

Customer Support serves Bambi (`inv-cb-001`, `-002`), Cornelius (`-003`),
Eustorgio (`-004`), Marmaduke (`-005`) and Berengar (`-006`). Trading serves
Cookie (`-007`, `-008`) and Cashmere (`-009`).

---

## Part A: Your IBAC Demo project (10 min, about 5 of them waiting)

You load CanBank into the **IBAC Demo** project. It's the project Labs 4–5
run the multi-agent demo against, so you provision it once, here. (A Sandbox
organization holds **two** projects at a time: this one, and the one Lab 6
creates. If you made the optional music project in Lab 1, delete it in the
Hub first.)

1. **Token Service keys.** The dataset registers the public half of the
   ibac-demo Token Service key, so make the key now. Lab 4 reuses it.

   ```bash
   cd $HUB/a2a/ibac-demo
   AUTH0_DOMAIN=$(python3 $BOOTCAMP/scripts/fill_env.py $WORK/shared-tenant.env --show AUTH0_DOMAIN | sed 's/.*=//')
   $WORK/.venv/bin/python $BOOTCAMP/scripts/gen_token_service_key.py --auth0-domain "$AUTH0_DOMAIN" > $WORK/ibac-demo-keys.out 2>&1 && chmod 600 $WORK/ibac-demo-keys.out

   # or with uv:
   # uv run $BOOTCAMP/scripts/gen_token_service_key.py --auth0-domain "$AUTH0_DOMAIN" > $WORK/ibac-demo-keys.out 2>&1 && chmod 600 $WORK/ibac-demo-keys.out
   ```

   **Checkpoint ✅**: both values are in the file. Check by name, without
   printing them (the plugin's secret guard blocks a `grep` of a keys file):
   `python3 $BOOTCAMP/scripts/fill_env.py $WORK/ibac-demo-keys.out --require TOKEN_SERVICE_CLIENT_SECRET,TOKEN_SERVICE_PUBLIC_JWK`.

   > Already have `token-service/token-service.yaml` from an earlier run? The
   > helper refuses to overwrite it, and that's right: keep the key. If
   > `ibac-demo-keys.out` is empty, print the values again with
   > `python3 $BOOTCAMP/scripts/gen_token_service_key.py --reprint > $WORK/ibac-demo-keys.out`.

2. **A copy of instant-stack.** The dataset creates its project in
   `europe-west1`; for a US Sandbox (`us.api.indykite.com`), switch the
   region before provisioning:

   ```bash
   cp -r $HUB/instant-stack $WORK/instant-stack-ibac
   cd $WORK/instant-stack-ibac
   cp .env.example .env
   sed -i.bak 's/"region": "europe-west1"/"region": "us-east1"/' data/ibac/manifest.json   # Linux: sed -i …
   grep '"region"' data/ibac/manifest.json     # expect "us-east1"
   python3 $BOOTCAMP/scripts/usernames.py --in-place data/ibac/nodes.json
   python3 $BOOTCAMP/scripts/stock_quote_resolver.py --in-place data/ibac
   ```

   The `usernames.py` line gives each person a `username`: their first name in lower
   case. The Data Explorer's search matches exact, case-sensitive values, and
   a person's `external_id` is their Auth0 id (`auth0|69c4…`), so this is how
   you'll find people: search `username` = `marmaduke`. It's only for
   searching (no policy reads it), and people still log in with their email.

   The last line points the `stock-quote` resolver (Part G4) at the course's
   quote service. The dataset uses Yahoo Finance's public endpoint, which
   often refuses.

   > The region is used once, when **Provision everything** creates the
   > project, and the app reads it when it starts. Run the `sed` (and the
   > other two lines) before you start the app. A project already created in `europe-west1` stays there:
   > delete it in the Hub and provision again to move it.

3. **Fill its `.env`:**

   ```bash
   python3 $BOOTCAMP/scripts/fill_env.py .env --profile instant-stack-ibac \
     --from $WORK/shared-tenant.env --from $WORK/secrets/indykite.env
   python3 $BOOTCAMP/scripts/fill_env.py .env --keys TOKEN_SERVICE_PUBLIC_JWK --from $WORK/ibac-demo-keys.out --set DATASET=ibac
   ```

   **Checkpoint ✅**: both end with `0 missing`. That includes all eight
   `AUTH0_SUB_*` values. Drive and CRM are placeholders, because those
   optional profiles aren't used.

4. **Provision**, then wait one minute for the data schema:

   ```bash
   pipenv install && pipenv run flask run

   # or with uv:
   # uv run --no-project --python 3.14 --with-requirements $BOOTCAMP/scripts/flask-apps-requirements.txt flask run
   ```

   Click **Provision everything** at `http://127.0.0.1:5000` (or run
   `python3 $BOOTCAMP/scripts/instant_stack_provision.py` in a second
   terminal). Stop the app with `Ctrl+C` when it's done.

   **While it provisions, start the image downloads for Labs 4–6** in a
   second terminal: the loop in [Lab 0, step 4](lab-0-workstation.md)
   (about 15 GB). It runs in the background through the rest of this lab,
   and Lab 4 then starts in minutes instead of half an hour. If it's
   already done, it finishes at once.

**Checkpoint ✅**: the Hub shows **IBAC Demo** (single region, US). Its
**Authorization** page lists **58** policies: 45 KBAC policies plus 13
knowledge-query policies (the ones tagged `ibac` or `explain`, such as *Get
Self*). **Data profile** shows 28 node types, including 8 `Agent`, 11
`Workflow` and 9 `Invoice`. Searching the attribute `username` for
`marmaduke` finds Marmaduke Doomington's `Person` node. The app wrote `APP_TOKEN` (your app agent
credential) and the ids of everything it created into this `.env`.

> Provisioned before you added the usernames (the search finds nothing)?
> Add them to the live project with Capture instead:
> `python3 $BOOTCAMP/scripts/usernames.py $WORK/instant-stack-ibac/data/ibac/nodes.json > $WORK/usernames-ibac.json`,
> then `python3 $BOOTCAMP/scripts/ik.py /capture/v1/nodes @$WORK/usernames-ibac.json`.
>
> Provisioned before you ran `stock_quote_resolver.py`? Replace the live
> resolver with the configuration API (instant-stack saved its id in its `.env`):
> `python3 $BOOTCAMP/scripts/stock_quote_resolver.py > $WORK/stock-quote-resolver.json`,
> then `python3 $BOOTCAMP/scripts/ik.py '/configs/v1/external-data-resolvers/{EXTERNAL_DATA_RESOLVER_ID_3}' @$WORK/stock-quote-resolver.json --method PUT --sa`.

> **Labs 4–5 use this project as it is after this lab.** What you add here
> (usernames, two KYC nodes, a decision, a read-only agent, a second token introspect,
> invoice policies merged into one) doesn't change their results. Part E removes its test edge again.

### How you'll call the APIs

Two credentials, two kinds of API:

| API | What it's for | Credential |
| --- | --- | --- |
| Configuration (`/configs/v1/…`) | Projects, applications, app agents, policies, queries, token introspects | Service-account token: `Authorization: Bearer <SA_TOKEN>` |
| Data plane: Capture, AuthZEN, ContX IQ | Writing the graph, asking it questions | App agent credential: `X-IK-ClientKey: <APP_TOKEN>` |

The helper `ik.py` makes either kind of call without printing a credential,
shows you the request, and redacts secrets in the answer. It reads
`$WORK/instant-stack-ibac/.env`, and fills `{PROJECT_ID}`-style
placeholders in the request body from it. The JSON bodies for this lab are
in `$BOOTCAMP/templates/lab3/`:

```bash
# run these in every new terminal you use for this lab
function ik { python3 "$BOOTCAMP/scripts/ik.py" "$@"; }   # add --sa for the configuration API
# or with uv: function ik { uv run "$BOOTCAMP/scripts/ik.py" "$@"; }
T=$BOOTCAMP/templates/lab3
VIV='auth0|69c40d640ba356c7db9f8c8d'; MIL='auth0|69c410bfb501d3a02bd01ea2'
MAR='auth0|69c4129b0ba356c7db9f91ab'; BAM='auth0|69c407f3b501d3a02bd0151e'
```

> Nothing magic happens in `ik.py`: it is one HTTP request with two or three headers.
> Read it (`$BOOTCAMP/scripts/ik.py`) if you want to write the same call in
> your own code.

---

## Part B: Applications, app agents and credentials (8 min)

Provisioning created three things that every call in this lab depends on.
Open the Hub → **IBAC Demo** → **Application**:

| Object | What it is | In your `.env` |
| --- | --- | --- |
| **Application** | Your software, as the platform knows it (here: the CanBank demo) | `APPLICATION_ID` |
| **App agent** | One runtime identity of that application, with a set of **API permissions** (its scopes) | `APP_AGENT_ID` |
| **App agent credential** | The secret that agent presents, as `X-IK-ClientKey`. It expires, and an agent can have several | `APP_TOKEN` |

1. Open the app agent `ibac-agent` and list its API permissions. Match each
   to what uses it in Labs 4–6:

   | Permission | Lets the agent… | Used by |
   | --- | --- | --- |
   | `Authorization` | ask AuthZEN (evaluation and the searches) | gateways (admission, capabilities), the ERP |
   | `Capture` | write nodes, relationships and properties directly | instant-stack, your own writes (Part E; Lab 5, Exercise 5) |
   | `ContXIQ` | run knowledge queries and `whoami` | gateways (`whoami`), the MCP server, the console's **why?** |
   | `ReadAuthZConfigs` | read the project's policies | the Intent Agent |
   | `ReadDataSchema` | read the graph's schema (types, no data) | the Intent Agent |
   | `EntityMatching`, `Audit` | entity matching, the audit trail | (not used in class) |

2. **Least privilege.** Create a second agent for the same application that
   may only ask AuthZEN, then give it a credential. `--save-credential`
   writes the new credential to a file instead of the screen. The
   credential's request body (`reader-credential.json`) has a
   `{READER_AGENT_ID}` placeholder: `ik.py` fills it from the variable you
   export, which ties the credential to the new agent. It also asks for an
   expiry time (`{EXPIRE_TIME}`, one day from now): with an expiry time the
   answer includes a ready-signed token for `X-IK-ClientKey`:

   ```bash
   ik /configs/v1/application-agents @$T/reader-agent.json --sa
   export READER_AGENT_ID=gid:…     # paste the "id" from the answer above
   export EXPIRE_TIME=$(python3 -c "import datetime as d; print((d.datetime.now(d.timezone.utc)+d.timedelta(days=1)).strftime('%Y-%m-%dT%H:%M:%SZ'))")
   ik /configs/v1/application-agent-credentials @$T/reader-credential.json --sa --save-credential $WORK/lab3-reader.env
   ```

3. Use the reader's credential (`--env $WORK/lab3-reader.env`) for a
   question, and for a write:

   ```bash
   ik /access/v1/evaluation "{\"subject\":{\"type\":\"Person\",\"id\":\"$VIV\"},\"action\":{\"name\":\"CAN_VIEW\"},\"resource\":{\"type\":\"Invoice\",\"id\":\"inv-cb-001\"}}" --env $WORK/lab3-reader.env
   ik /capture/v1/relationships @$T/kyc-relationships.json --env $WORK/lab3-reader.env
   ```

**Checkpoint ✅**: the evaluation answers (`{"decision": true}`), the capture is
refused: `401` *insufficient API access level for appAgent*. The same application, two agents, two scopes.

> **What's in a credential?** The answer's `application_agent_config` holds
> a signed **token** (what `X-IK-ClientKey` carries) and the agent's
> **private key**. `ik.py` saves the whole answer to
> `lab3-reader.env.answer.json` (mode 600) and never prints it. Treat it
> like a password, and delete it with the other files at the end.

> 💭 The gateways in Labs 4–6 all share one app agent credential, with every
> permission. What would you split, and why, in a customer's production
> deployment? (Hint: which component needs `Capture`?)

---

## Part C: Capture: getting data in (6 min)

The **Capture API** writes the graph directly: nodes, relationships and
their properties. It's for ingestion pipelines and sync jobs, and it isn't
policy-checked: holding the `Capture` permission is the authorization. (Part
G shows the policy-checked way to write.)

1. Look at what you're about to write:
   `cat $T/kyc-nodes.json $T/kyc-relationships.json`. Two `KycCheck` nodes,
   each linked from a customer by `HAS_KYC`.

   Every property can carry **metadata**: facts *about the value*, not about
   the node.

   | Field | Meaning |
   | --- | --- |
   | `source` | Where the value came from (a system, a document, an issuer) |
   | `assurance_level` | How much to trust it: 1, 2 or 3 |
   | `verified_time` | When it was last verified |
   | `custom_metadata` | Anything else, as an object |

   Bambi's check was a passport scan (assurance 3), and its `custom_metadata`
   keeps the scanner's **transaction id**, so anyone can trace the status back
   to the scan that produced it. Marmaduke's was a web form (assurance 1).
   Same `status: passed`, very different trust. (`custom_metadata` is a set of
   key-value pairs: here `transaction_id` and `scanner_id`.)

2. Write them (nodes first, then the relationships that point at them):

   ```bash
   ik /capture/v1/nodes @$T/kyc-nodes.json
   ik /capture/v1/relationships @$T/kyc-relationships.json
   ```

3. In the Data Explorer, search `external_id` = `kyc-bambi-1`. Open the
   `status` property and find its metadata, including the passport scan's
   transaction id. Then search `refund_policy` (a
   `Document`): the dataset itself records where its `name` came from
   (`source: Sharepoint`).

**Checkpoint ✅**: both nodes exist, each with one incoming `HAS_KYC`, and
the metadata shows on `status`.

> Capture is an **upsert**: send the same node again with a changed value
> and it's updated, not duplicated. Nodes are identified by `type` +
> `external_id`; `external_id` is unique per type, not across the graph.
> Deletes have their own endpoints (`/capture/v1/nodes/delete`,
> `…/relationships/delete`, `…/nodes/properties/delete`).

> 💭 A policy could require `assurance_level >= 2` before a KYC status
> counts. Where else would metadata change a decision for a bank?

---

## Part D: A policy, read and evaluated (12 min)

Open the Hub → **IBAC Demo** → **Authorization**, and open
**Staff can view invoice**:

```json
"subject":  { "type": "Person" },
"actions":  [ "CAN_VIEW" ],
"resource": { "type": "Invoice" },
"condition": { "cypher":
  "MATCH (subject:Person)-[:WORKS_IN]->(:Department)-[:SERVES]->(:Customer)-[:HAS_INVOICE]->(resource:Invoice)" }
```

Read it as a sentence: *a Person may `CAN_VIEW` an Invoice when the graph
has a path from them, through a department they work in and a customer it
serves, to that invoice.* The policy names no person and no invoice: the
graph decides who matches.

Two more policies grant the **same** action on invoices, by other paths:

| Policy | Path |
| --- | --- |
| Customer sees own invoice | `Person -IS_CUSTOMER-> Customer -HAS_INVOICE-> Invoice` |
| Guardian sees a minor child's invoice | `Person -PARENT_OF-> child (a minor) … -HAS_INVOICE-> Invoice` |

### AuthZEN at a glance

AuthZEN is an OpenID standard API for asking an authorization service
questions. Every request names a **subject**, an **action** and a
**resource**. Leave one out (or leave out its `id`) and the request becomes a
search for it. All five are `POST` with the app agent credential (`ik` sends
it):

| Endpoint | The question | Leave out | Answer |
| --- | --- | --- | --- |
| `/access/v1/evaluation` | May *this* subject do *this* to *this* resource? | nothing | `{"decision": true}` |
| `/access/v1/evaluations` | Many evaluations in one call | – | `{"evaluations": [{"decision": true}, {"decision": false}, …]}`, in request order |
| `/access/v1/search/resource` | Which resources may this subject act on? | the resource `id` | `{"results": [{"type": "Invoice", "id": "inv-cb-001"}, …]}` |
| `/access/v1/search/subject` | Who may act on this resource? | the subject `id` | `{"results": [{"type": "Person", "id": "auth0\|…"}, …]}` |
| `/access/v1/search/action` | What may this subject do to this resource? | the `action` | `{"results": [{"name": "CAN_VIEW"}, …]}` |

An **evaluation** (may Vivienne view `inv-cb-001`?):

```json
{
  "subject":  { "type": "Person",  "id": "auth0|69c40d640ba356c7db9f8c8d" },
  "action":   { "name": "CAN_VIEW" },
  "resource": { "type": "Invoice", "id": "inv-cb-001" }
}
```

**Evaluations** (one call, several questions). A top-level `subject` or
`action` is the default for every entry, and an entry can override it. Here
the action is shared and each entry has its own person (Vivienne, then
Bambi):

```json
{
  "action": { "name": "CAN_VIEW" },
  "evaluations": [
    { "subject":  { "type": "Person",  "id": "auth0|69c40d640ba356c7db9f8c8d" },
      "resource": { "type": "Invoice", "id": "inv-cb-001" } },
    { "subject":  { "type": "Person",  "id": "auth0|69c407f3b501d3a02bd0151e" },
      "resource": { "type": "Invoice", "id": "inv-cb-005" } }
  ]
}
```

A **resource search** (which invoices may Vivienne view?): the resource has a
`type` but no `id`. Part F runs all three searches.

```json
{
  "subject":  { "type": "Person",  "id": "auth0|69c40d640ba356c7db9f8c8d" },
  "action":   { "name": "CAN_VIEW" },
  "resource": { "type": "Invoice" }
}
```

Any request can also carry a `context`, for example `input_params` that a
policy reads (a budget, a limit). This course doesn't need it.

**Predict** each decision (true or false) and which policy decides it, then
ask AuthZEN. The facts are in the cheat sheet's
[customers and invoices](../reference/cheatsheet.md#customers-and-invoices-ibac) table: who
serves each customer, which customers are minors and who their guardians
are. The invoice policies are listed under it.

```bash
ik /access/v1/evaluation "{\"subject\":{\"type\":\"Person\",\"id\":\"$VIV\"},\"action\":{\"name\":\"CAN_VIEW\"},\"resource\":{\"type\":\"Invoice\",\"id\":\"inv-cb-001\"}}"
```

For the rest of the table, a small helper saves typing. It prints one line
per question:

```bash
ev() { printf '%s %s -> ' "$1" "$2"; ik /access/v1/evaluation "{\"subject\":{\"type\":\"Person\",\"id\":\"$1\"},\"action\":{\"name\":\"CAN_VIEW\"},\"resource\":{\"type\":\"Invoice\",\"id\":\"$2\"}}" --quiet | tr -d '\n '; echo; }
ev $VIV inv-cb-007
```


| # | Subject | Invoice | Your prediction | Decision |
| --- | --- | --- | --- | --- |
| 1 | Vivienne (`$VIV`) | `inv-cb-001` (Bambi) | | |
| 2 | Vivienne | `inv-cb-007` (Cookie) | | |
| 3 | Millicent (`$MIL`) | `inv-cb-007` | | |
| 4 | Bambi (`$BAM`) | `inv-cb-001` | | |
| 5 | Bambi | `inv-cb-005` (Marmaduke) | | |
| 6 | Marmaduke (`$MAR`) | `inv-cb-006` (Berengar, his son) | | |

<details><summary>Expected</summary>

1 **true**: staff path (Support serves Bambi). 2 **false**: Support doesn't
serve Cookie. 3 **true**: Millicent also works in Trading, which does.
4 **true**: customer path. 5 **false**: no path from Bambi to Marmaduke's
invoice. 6 **true**: guardian path (Berengar is a minor). Marmaduke works in
Business Operations, which serves nobody, so the staff policy never matches
him.

The answer is `{"decision": true}` or `{"decision": false}`. AuthZEN doesn't
say *which* policy matched: any matching policy is enough.
</details>

**The same six questions in one call.** The body is
`$T/invoice-evaluations.json`: the action once at the top, and one entry per
row with its own person and invoice:

```bash
ik /access/v1/evaluations @$T/invoice-evaluations.json
```

The six decisions come back in the table's order. Use `/evaluations` when you
know exactly which cells to check (a screen's buttons, a page of records),
and a search when you want the list.

> 💭 Customers, guardians and staff all see invoices, by three different
> rules. Where would that logic live in an application without a graph?

---

## Part E: Authorization is data (6 min)

The question for this part: **may Marmaduke start the ERP workflow**
(`wf-erp-console`, the workflow behind the ERP agent)? You'll ask it three
times and change the answer without touching a policy.

**The rule** is the policy for workflows. In words: a person may
`CAN_TRIGGER` a workflow when a department they work in can trigger it,
**or** when they have their own direct `CAN_TRIGGER` edge to it. In Cypher:

```
MATCH (subject:Person)-[:WORKS_IN|CAN_TRIGGER*..3]->(resource:Workflow)
```

`*..3` means a path of up to three of those edges:
`Person -WORKS_IN-> Department -CAN_TRIGGER-> Workflow` is two, and a direct
`Person -CAN_TRIGGER-> Workflow` is one.

**The facts.** The cheat sheet's
[departments and workflows](../reference/cheatsheet.md#departments-and-workflows-ibac) tables
say who can trigger `wf-erp-console`, and Marmaduke's row in the cast table
says which department he works in and which workflow he can trigger
directly. (To see the same in the graph: in the Data Explorer, search
`external_id` = `wf-erp-console`, then `username` = `marmaduke`.)

**Predict** each answer (true or false), then run the steps below:

| # | When | Your prediction | Decision |
| --- | --- | --- | --- |
| 1 | As the data is now | | |
| 2 | After you add a direct `CAN_TRIGGER` edge from Marmaduke to `wf-erp-console` | | |
| 3 | After you delete that edge again | | |

1. Ask AuthZEN (prediction 1):

   ```bash
   ik /access/v1/evaluation "{\"subject\":{\"type\":\"Person\",\"id\":\"$MAR\"},\"action\":{\"name\":\"CAN_TRIGGER\"},\"resource\":{\"type\":\"Workflow\",\"id\":\"wf-erp-console\"}}"
   ```

2. Add the edge with the **Capture API**, the same API that loaded data in
   Part C:

   ```bash
   ik /capture/v1/relationships "{\"relationships\":[{\"source\":{\"type\":\"Person\",\"external_id\":\"$MAR\"},\"target\":{\"type\":\"Workflow\",\"external_id\":\"wf-erp-console\"},\"type\":\"CAN_TRIGGER\",\"properties\":[]}]}"
   ```

3. Ask step 1 again (prediction 2; wait a few seconds if it's still false).
   Then delete the edge and ask once more (prediction 3):

   ```bash
   ik /capture/v1/relationships/delete "{\"relationships\":[{\"source\":{\"type\":\"Person\",\"external_id\":\"$MAR\"},\"target\":{\"type\":\"Workflow\",\"external_id\":\"wf-erp-console\"},\"type\":\"CAN_TRIGGER\"}]}"
   ```

**Checkpoint ✅**: compare the three decisions with your predictions.

<details><summary>Expected</summary>

**false → true → false.** Only Support and Trading can trigger
`wf-erp-console`. Marmaduke works in Business Operations, and his only
direct edge goes to `wf1`, so at first there's no path. The new edge is a
one-edge path, so the answer becomes true. Deleting it removes the path
again.
</details>

You changed a decision twice without touching a policy, a deployment or a
line of code, using the same Capture API you load data with: a relationship
*is* a permission.

> This is the lesson the whole course rests on. In Lab 5, Exercise 5, you
> let Marmaduke into the ERP with the same kind of edge, and the gateways
> change their answer within their cache time.

---

## Part F: Ask the graph questions (15 min, with the tidy-up)

An evaluation answers *may they?* AuthZEN has three searches for the other
questions (their shapes are in Part D, *AuthZEN at a glance*). Predict
first, then run each.

**The facts.** The three invoice policies from Part D (staff, customer,
guardian) decide `CAN_VIEW`. Don't count invoices in the Data Explorer: it
shows one node at a time. Use the cheat sheet's
[customers and invoices](../reference/cheatsheet.md#customers-and-invoices-ibac)
table (each invoice, its customer, and the department that serves them)
and the *Works in* column of the cast table. For question 3, use the
invoice policies table under it (each policy's action, and who it matches)
and the invoice's status.
That a search answers this in one call, when the UI can't, is the point of
this part.

1. **What may Vivienne view?** (search resource: no resource id)

   ```bash
   ik /access/v1/search/resource "{\"subject\":{\"type\":\"Person\",\"id\":\"$VIV\"},\"action\":{\"name\":\"CAN_VIEW\"},\"resource\":{\"type\":\"Invoice\"}}"
   ```

   Then the same for Millicent (`$MIL`) and Bambi (`$BAM`).

2. **Who may view Marmaduke's invoice?** (search subject: no subject id)

   ```bash
   ik /access/v1/search/subject "{\"subject\":{\"type\":\"Person\"},\"action\":{\"name\":\"CAN_VIEW\"},\"resource\":{\"type\":\"Invoice\",\"id\":\"inv-cb-005\"}}"
   ```

3. **What may each of them do to an invoice?** (search action: no action)

   ```bash
   ik /access/v1/search/action "{\"subject\":{\"type\":\"Person\",\"id\":\"$VIV\"},\"resource\":{\"type\":\"Invoice\",\"id\":\"inv-cb-005\"}}"
   ik /access/v1/search/action "{\"subject\":{\"type\":\"Person\",\"id\":\"$MAR\"},\"resource\":{\"type\":\"Invoice\",\"id\":\"inv-cb-005\"}}"
   ```

<details><summary>Expected</summary>

1. Vivienne: **6** invoices, `inv-cb-001` to `-006` (everyone Support
   serves). Millicent: **9** (Support and Trading). Bambi: **2**, her own.
   These are exactly the rows the ERP returns in Lab 5, Exercise 1: the ERP
   runs this search and turns the ids into a SQL `WHERE` clause.
2. Vivienne and Millicent (staff path) and Marmaduke (customer path).
3. Vivienne: `CAN_VIEW` only. Marmaduke: `CAN_VIEW` **and** `VIEW_INVOICE`.
   `VIEW_INVOICE` comes from a customer-only policy, *Views invoice*. He
   doesn't get `VIEW_UNPAID_INVOICE`: *Views unpaid invoice* matches only
   invoices whose status is `open`, and `inv-cb-005` is `overdue`.
</details>

> 💭 Answer 3 matters later. Two actions read invoices: `CAN_VIEW` (staff
> and customers) and `VIEW_INVOICE` (customers only). In Lab 5, Exercise 6,
> the Intent Agent has to pick one from a prompt. If it picks
> `VIEW_INVOICE` for a staff member, every check passes and the answer is
> empty. Now you know why.

### Tidy up: one rule, two policies (8 min)

Question 3 gave Marmaduke two actions on his own invoice, from two
policies. Look at both (in the Hub: **Authorization** → *Customer sees own
invoice* and *Views invoice*, or with the configuration API):

```bash
ik /configs/v1/authorization-policies/{KBAC_POLICY_ID_4} --sa    # expect "name": "customer-own-invoice"
ik /configs/v1/authorization-policies/{KBAC_POLICY_ID_25} --sa   # expect "name": "customer-views-invoice"
```

Check the two names before you change anything: provisioning saved the ids
by their position in the dataset. Same subject, same resource, same
condition (the person is the customer who has the invoice); only the action
differs. It's one rule written twice, so whoever next changes who counts as
"the customer" has to change it in two places.

1. **Predict.** You'll merge them: *Customer sees own invoice* gets both
   actions, and *Views invoice* is switched off. Which of these six answers
   will change? Each entry has its own subject **and** action, so no defaults
   are needed. Run it now and keep the answer:

   ```bash
   cat $T/invoice-consolidation-check.json
   ik /access/v1/evaluations @$T/invoice-consolidation-check.json
   ```

   You can make the next two changes in the Hub or with the configuration
   API. The Hub is quicker; the API is what a script or pipeline would do.

2. **Merge.** Add `VIEW_INVOICE` to the `actions` of *Customer sees own
   invoice*.

   - **In the Hub:** **Authorization** → *Customer sees own invoice*, edit
     the policy, add `"VIEW_INVOICE"` to `actions`, and save.
   - **With the API:** copy the policy, edit it, and send the whole policy
     back with `PUT` (a `PUT` replaces the whole policy):

   ```bash
   cp $T/customer-own-invoice.json $WORK/customer-own-invoice.json
   # edit $WORK/customer-own-invoice.json:  "actions": ["CAN_VIEW", "VIEW_INVOICE"]
   ik /configs/v1/authorization-policies/{KBAC_POLICY_ID_4} @$WORK/customer-own-invoice.json --sa --method PUT
   ```

3. **Switch off** *Views invoice*: set its status to `INACTIVE`. An
   inactive policy is kept but ignored in decisions, so you can turn it back
   on (`ACTIVE`) if you need to.

   - **In the Hub:** **Authorization** → *Views invoice*, change its status
     to inactive, and save.
   - **With the API:** send the whole policy again with only the status
     changed:

   ```bash
   cp $T/customer-views-invoice.json $WORK/customer-views-invoice.json
   # edit $WORK/customer-views-invoice.json:  "status": "INACTIVE"
   ik /configs/v1/authorization-policies/{KBAC_POLICY_ID_25} @$WORK/customer-views-invoice.json --sa --method PUT
   ```

   A `422` saying there's *nothing to change* means the file still matches
   what's stored: check your edit.

4. **Test.** Run step 1's call again, and question 3's action search for
   Marmaduke. Compare with what you kept.

**Checkpoint ✅**: the same six decisions as in step 1, and Marmaduke still
gets `CAN_VIEW` and `VIEW_INVOICE` on `inv-cb-005`. Reading *Views invoice*
again (the first command of this section) shows `"status": "INACTIVE"`.

<details><summary>Expected</summary>

Nothing changes: true, true, true, false, false, true, before and after.
AuthZEN never says which policy matched (Part D), only whether one did, so
the same rule in one active policy gives the same answers. The two `false` rows
check that the merge didn't widen anything: Marmaduke may *see* Berengar's
invoice (the guardian policy gives `CAN_VIEW`) but not `VIEW_INVOICE` it,
and staff like Vivienne never get `VIEW_INVOICE`.
</details>

> That's a policy refactor with a regression test: change the policies,
> rerun the same `/evaluations` call, compare. The call doesn't care how the
> rules are split, only what they decide.

---

## Part G: ContX IQ: data out and data in (20 min)

A **knowledge query** is a named query with its own policy. The policy says
which part of the graph the caller may touch (and, for writes, which node
and relationship types it may create); the query says what to return or
write. It runs **as someone**: as a person (you send their token) or as the
application itself (`_Application`). Agents call these queries as tools
through the IndyKite MCP server in Labs 4–6.

### G1. Egress: one query, different rows

1. Get Vivienne's and Millicent's tokens. The IBAC Demo project trusts
   the `ibac-console` audience:

   ```bash
   python3 $BOOTCAMP/scripts/person_token.py vivienne --audience ibac-console --out $WORK/vivienne.token
   python3 $BOOTCAMP/scripts/person_token.py millicent --audience ibac-console --out $WORK/millicent.token
   ```

2. Each query has a **name** and an **id**, and the execute call takes
   either in its `id` field. This lab uses the names: *Get My Family* is
   `get-my-family`, *Get Decisions* `get-decisions`, *Store Decision*
   `store-decision` (the dataset's `manifest.json` lists every name). A name
   says what runs, and it's the same in every project. The ids (`gid:…`)
   differ per project: provisioning saved them in the `.env` by slot
   (`CIQ_QUERY_ID_14` is *Get My Family*), and a demo's `.env` still needs
   those.

3. **Predict** who each of them gets (the cheat sheet's
   [households](../reference/cheatsheet.md#households-and-managers-ibac) table), then run
   *Get My Family* as each of them, with the same request body:

   ```bash
   ik /contx-iq/v1/execute '{"id":"get-my-family","input_params":{}}' --token-file $WORK/millicent.token
   ik /contx-iq/v1/execute '{"id":"get-my-family","input_params":{}}' --token-file $WORK/vivienne.token
   ```

4. Run it once more **without** a token file.

<details><summary>Expected</summary>

Millicent gets her spouse Percival and her daughter Tokenina (a minor, with
her Youth Savings account). Vivienne gets her own household. The query
starts from `MATCH (subject:Person {external_id: $token.sub})`: the platform
validates the token (a **token introspect** configured in the project) and
puts its claims in `$token`, so nobody can ask for someone else's family by
changing a parameter. Without a token there is no subject, and you get an
error or nothing.
</details>

> 💭 The request body was identical. What decided the rows: the query, its
> policy, or the token?

### G2. Ingress: a write the policy has to allow

*Store Decision* records a support decision: it creates a `Decision` node
and links it to the policy document it applies, the ticket it closes and the
person who made it. Open its CIQ policy in the Hub (**Authorization** →
*Store Decision*) and read the two halves:

- **condition**: the caller must reach the document through their
  department (`WORKS_IN|CAN_ACCESS|CONTAINS`), and the ticket must be
  assigned to their department;
- **allowed_upserts**: it may create `Decision` nodes and three relationship
  types (`APPLIES`, `MADE`, `CLOSED_BY`), and nothing else.

**Predict**: may Vivienne record a decision on `ticket_002` (Cookie's
ticket, assigned to Support) under `refund_policy`? The facts are in the
cheat sheet's [documents and tickets](../reference/cheatsheet.md#documents-tickets-and-live-data-ibac)
table: which folder holds `refund_policy`, and which department may access
it. Then do it:

```bash
cat $T/store-decision.json
ik /contx-iq/v1/execute @$T/store-decision.json --token-file $WORK/vivienne.token
```

Now read it back through *Get Decisions*, as Vivienne:

```bash
ik /contx-iq/v1/execute '{"id":"get-decisions","input_params":{"document_external_id":"refund_policy"}}' --token-file $WORK/vivienne.token
```

<details><summary>Expected</summary>

The write succeeds and returns `decision-lab3-1` with its three
relationships. *Get Decisions* lists it next to the dataset's
`decision_001`, with Vivienne as the actor and Cookie's account. Someone in
Trading only (Cookie) would be refused: her department doesn't reach
`cs_policy`, and the ticket isn't assigned to Trading. Compare with Capture
(Part C): the same kind of write, but here a **policy about the caller**
decides, and the token says who the caller is.
</details>

### G3. Egress as the application, with metadata

Some queries run as the application itself, with no person: the console's
**why?** dialog in Lab 5 works that way. Create one that reads the KYC checks
from Part C, metadata included. A knowledge query is two configuration
objects: the **CIQ policy** first, then the **query** that points at it:

```bash
ik /configs/v1/authorization-policies @$T/kyc-policy.json --sa
export KYC_POLICY_ID=gid:…     # the "id" from the answer; fills {KYC_POLICY_ID} in kyc-query.json
ik /configs/v1/knowledge-queries @$T/kyc-query.json --sa
ik /contx-iq/v1/execute '{"id":"lab3-kyc-checks","input_params":{}}'      # by the name you gave it
```

Look at the policy: its subject is `_Application`, so no token file. And the
query: metadata is read as a path under the property,
`kyc.property.status.metadata.assurance_level`.

**Checkpoint ✅**: two rows, Bambi's with assurance level 3 and source
`passport-scanner`, Marmaduke's with 1 and `web-form`.

> 💭 This query can read every customer's KYC status, because the
> application is the subject. When is that right, and when should a query run
> as the person instead?

### G4. Data references: live values the graph doesn't store

Some properties hold no value. They point to an **external data resolver**:
an HTTP call, configured in the project, that the platform makes when the
value is needed. Such a property is a **data reference**. The value is
fetched for that request only and never written to the graph. The CanBank
data has three: `hq_weather`'s `current` and `units` (resolvers `weather`
and `weather-units`), and `stock_quote`'s `price` (resolver `stock-quote`).

1. **Look.** In the Data Explorer, search `external_id` = `hq_weather`.
   `location`, `latitude` and `longitude` are stored values; `current` and
   `units` are references to the resolvers.

2. **Read the resolver**, by its name:

   ```bash
   ik '/configs/v1/external-data-resolvers/weather?project_id={PROJECT_ID}' --sa
   ```

   Find the `url`: `…latitude={$latitude || 51.5072}&longitude={$longitude || -0.1276}…`.
   Each `{$name || default}` is filled from the **input parameters of the
   request** that needs the value, with London HQ as the default. The
   `response_selector` picks the part of the API's answer the property gets.

3. **Predict, then run** *Get HQ Weather* as Vivienne: first with no input
   parameters, then for Oslo. What will `current` hold each time, and what
   will the second call change in the graph? (If a token has expired, get
   a new one as in G1.)

   ```bash
   ik /contx-iq/v1/execute '{"id":"get-hq-weather","input_params":{}}' --token-file $WORK/vivienne.token
   ik /contx-iq/v1/execute '{"id":"get-hq-weather","input_params":{"latitude":59.91,"longitude":10.75}}' --token-file $WORK/vivienne.token
   ```

4. **Who may trigger it?** *Get Stock Quote* reads `stock_quote`'s `price`,
   and its resolver needs a `ticker`. The query's policy is the path
   `Person -WORKS_IN-> Department -CAN_RETRIEVE-> Quote`, and only Trading
   has `CAN_RETRIEVE` on the quote. Predict for Millicent (Support and
   Trading) and for Vivienne (Support), then run:

   ```bash
   ik /contx-iq/v1/execute '{"id":"get-stock-quote","input_params":{"ticker":"AAPL"}}' --token-file $WORK/millicent.token
   ik /contx-iq/v1/execute '{"id":"get-stock-quote","input_params":{"ticker":"AAPL"}}' --token-file $WORK/vivienne.token
   ```

**Checkpoint ✅**: two different weather readings from the same node, and a
price for Millicent only.

<details><summary>Expected</summary>

Weather: London's current reading, then Oslo's, both from `hq_weather`.
Its stored `latitude` and `longitude` still say London: the URL took its
values from your request, not from the node. Nothing was written to the
graph; run it again later and the reading changes.

Stock quote: Millicent gets the live price for `AAPL` (her Trading
department may retrieve the quote). Vivienne gets nothing: there's no path
from her to the quote, so there's nothing for her to read. If Millicent gets
**424 Failed Dependency**, the outside API didn't answer: the quote
service doesn't know the ticker, or it was asleep (its first call can take
about 10 seconds; run it again). The whole request fails, with no
partial result: that's the price of fetching live.
</details>

> A `2.0-kbac` policy condition can read a data reference too, with values
> from the AuthZEN request's `context.input_params` (Part D mentions
> `context`). `3.0-kbac` policies can't.

> 💭 Why keep a stock price or the weather out of the graph, and fetch it
> on demand? What does that cost you on every request?

---

## Part H: Token introspection: trusting someone else's tokens (8 min)

Every person token in this lab came from Auth0, not from IndyKite. A **token
introspect** tells the platform how to trust such a token and which node it
stands for. Provisioning created one; open it in the Hub (**Token
introspect**), or look at the dataset's definition:

```json
"ikg_node_type": "Person",
"jwt_matcher":   { "issuer": "https://<your tenant>/", "audience": "ibac-console" },
"claims_mapping": {},
"offline_validation": {},
"perform_upsert": true
```

| Field | Meaning |
| --- | --- |
| `jwt_matcher` | Which tokens this applies to: exact `iss` and `aud` |
| `offline_validation` | Check the signature against the issuer's public keys (`.well-known/jwks.json` when empty) |
| `ikg_node_type` | The node type the token's `sub` is matched against, by `external_id` |
| `claims_mapping` | Which claims become properties on that node |
| `perform_upsert` | Just-in-time provisioning: create the node on first use, or update it from the claims |

That's why `$token.sub` worked in Part G, and why Part G's tokens had to have
the `ibac-console` audience.

1. **Add a second introspect**, for the other audience (`ibac-people`, used
   in Lab 6), that also copies the token's `azp` claim (the Auth0 client the
   person logged in through) onto the Person node as `login_client`:

   ```bash
   cat $T/introspect-people.json
   ik /configs/v1/token-introspects @$T/introspect-people.json --sa
   ```

2. Get an `ibac-people` token for Vivienne (the default audience) and ask the
   platform who it is:

   ```bash
   python3 $BOOTCAMP/scripts/person_token.py vivienne --out $WORK/vivienne-people.token
   ik /contx-iq/v1/whoami --method GET --token-file $WORK/vivienne-people.token
   ```

   > Just created the introspect? The platform can take about a minute to
   > start using it, so a `401 Invalid token` straight away is normal. Wait
   > a minute and run `whoami` again.

3. In the Data Explorer, search `username` = `vivienne`, open her `Person`
   node and find `login_client`. Compare it with the `azp` in
   `python3 $BOOTCAMP/scripts/person_token.py vivienne --claims`.

**Checkpoint ✅**: `whoami` resolves the token to Vivienne's Person node,
and the node now has `login_client` = the token's `azp`.

<details><summary>What just happened</summary>

The platform found the introspect whose issuer and audience matched,
validated the signature offline, matched `sub` to the Person with that
`external_id`, and, because `perform_upsert` is on, wrote the mapped claim
onto the node. If no Person had that `external_id`, it would have created
one: that's how a new employee's first login can put them in the graph.
Before step 1, the same token would have been rejected: nothing trusted the
`ibac-people` audience in this project.
</details>

> 💭 Which claims from your customer's identity provider would you map, and
> which would you rather keep out of the graph?

---

## Part I: Tokens and delegation (8 min)

So far the *application* asked about a person. In the agent demos, an
**agent** acts for a person, and every hop has to prove it.

1. **Decode the two identities** you met in Lab 2:

   ```bash
   python3 $BOOTCAMP/scripts/person_token.py vivienne --audience ibac-console --claims
   ```

   Vivienne's `sub` is her `Person` node's `external_id`. An agent's own
   token (Lab 2, Part A) has `sub` = `<client_id>@clients`: its `Agent` node.

2. **The delegation token.** When Vivienne's request reaches the first agent
   gateway, the gateway sends both tokens to the **Token Service**
   (RFC 8693 token exchange) and gets back one short-lived token:

   ```json
   {
     "sub": "auth0|69c40d640ba356c7db9f8c8d",
     "act": { "sub": "<orchestrator>@clients" },
     "aud": ["ibac-console"],
     "exp": "… 5 minutes later …"
   }
   ```

   At the next hop the orchestrator's token is exchanged again, and `act`
   nests one level deeper: the **newest** agent is the outermost `act`, and
   the first agent is nested deepest. At the retriever's gateway:

   ```json
   "act": { "sub": "<retriever>@clients",
            "act": { "sub": "<orchestrator>@clients" } }
   ```

   The platform flattens that into the **act chain**, a list in **call
   order**, first agent first: `[orchestrator, retriever]`. Same agents,
   read in opposite directions: unwrap the token from the inside out to get
   the list.
   You'll see these tokens on the console's cards in Lab 5, Exercise 3.

3. **The admission question.** Each gateway asks AuthZEN one question
   before it lets the request through: *may this person reach this agent
   through this chain?* Open the policy **Person can reach agent (gateway
   admission)** in the Hub and read its condition:

   ```
   MATCH (subject:Person)-[:WORKS_IN|CAN_TRIGGER*..3]->(wf:Workflow)
   MATCH (wf)-[rels:INVOKES*]->(resource:Agent)
   WHERE ALL(r IN rels WHERE r.workflow_name = wf.external_id AND endNode(r):Agent)
     AND [r IN rels | endNode(r).external_id] = $ik_token.act_chain
   ```

   The cheat sheet's [workflows](../reference/cheatsheet.md#departments-and-workflows-ibac)
   table gives each workflow's agent chain and who can trigger it. (In the
   Data Explorer, open `wf1` and follow its `INVOKES` edges to see the
   same.)

**Predict**, using the cheat sheet:

| Person | Chain at the retriever's gateway | Admitted? |
| --- | --- | --- |
| Vivienne | `[orchestrator, retriever]` (the path of `wf1`) | |
| Vivienne | `[retriever]` (someone calls the retriever directly) | |
| Marmaduke | `[orchestrator, retriever]` | |
| Bambi | `[orchestrator, retriever]` | |

<details><summary>Expected</summary>

Vivienne via `wf1`: **yes**. Her department can trigger `wf1`, and the chain
equals the path of `INVOKES` edges from `wf1` to the retriever. Directly:
**no**, because no workflow's path is just `[retriever]`, so skipping the
orchestrator doesn't work. Marmaduke: **yes**, through his direct
`CAN_TRIGGER` edge to `wf1`. Bambi: **no**: she can trigger no workflow.
You'll check these on real gateways in Lab 5, Exercise 5.

The chain comes from `$ik_token`: the delegation token the gateway sends in
`X-IK-Token`. You can't fake it in an AuthZEN call, which is the point.
</details>

> 💭 What would you lose if a gateway forwarded the agent's own token to the
> next hop instead of a delegation token? (It was a Lab 2 question; you now
> have what you need to answer it.)

---

## Part J: The map (3 min)

Every check in Labs 4–6 is one of these. Keep this table open.

| Question | Who asks | Who decides | What decides it |
| --- | --- | --- | --- |
| Is this token genuine, and who is it? | Gateway (introspection) | Auth0 / Token Service keys | Signatures, audience, expiry |
| May this person reach this agent, through this chain? (**admission**) | Gateway | Platform (AuthZEN) | Graph + *Person can reach agent* policy + `act_chain` |
| Which tools or skills may this caller use here? (**capabilities**) | Gateway | Platform (AuthZEN) | Graph (`HAS` edges, workflows) + *Person can use …* policies |
| What does the prompt ask for? (**intent**, Labs 5–6) | Gateway | Intent Agent (an LLM) | The prompt, the data schema and the policies' vocabulary |
| Does the agent declare what the intent needs? (**coverage**, Lab 6) | Gateway | Gateway | The agent card's COAZ mappings |
| Which rows may this person see? (**data**) | Service or MCP server | Platform (AuthZEN search, ContX IQ) | Graph + policies |
| Whose token is this, as a node? | Platform | Token introspect | Issuer, audience, signature; `sub` → `external_id`; claims mapping |
| May this application call this API at all? | Platform | App agent permissions | The credential's agent and its API permissions |

One idea runs through every row: **the gateways enforce, the graph
decides.** The LLM only interprets the prompt; it never grants anything.

---

## Clean-up

Keep the project: Labs 4–5 use it. Delete the token and credential files
when you're done:

```bash
rm $WORK/vivienne.token $WORK/millicent.token $WORK/vivienne-people.token $WORK/lab3-reader.env $WORK/lab3-reader.env.answer.json
```

The reader agent's credential expires after a day; delete the agent in the
Hub if you like. If a Part E step failed half-way, run its delete command
again so Marmaduke doesn't keep a stray edge.

## Review questions

1. Why does the AuthZEN call use the app agent credential and not the
   service-account token?
   <details><summary>Answer</summary>AuthZEN, ContX IQ and Capture are
   data-plane APIs. They authenticate the application with its app agent
   credential (<code>X-IK-ClientKey</code>). The service-account token is for
   the configuration API: creating projects, policies and queries.</details>
2. A policy grants `CAN_VIEW` on `Invoice`. Name two ways to make Vivienne
   able to view `inv-cb-007` without editing any policy.
   <details><summary>Answer</summary>Add a <code>WORKS_IN</code> edge from her
   to Trading, or a <code>SERVES</code> edge from Customer Support to Cookie's
   customer node. Either creates the path the policy matches.</details>
3. What's the difference between `search/resource` and `search/subject`?
   <details><summary>Answer</summary><code>search/resource</code> fixes the
   subject and returns the resources they may act on ("what may Vivienne
   view?"). <code>search/subject</code> fixes the resource and returns the
   subjects who may act on it ("who may view this invoice?").</details>
4. Why can't a caller read Millicent's family by passing her id as a
   parameter to *Get My Family*?
   <details><summary>Answer</summary>The query takes the subject from
   <code>$token.sub</code>, the validated person token, not from an input
   parameter.</details>
5. In a delegation token, what are `sub` and `act.sub`, and what is the act
   chain?
   <details><summary>Answer</summary><code>sub</code> is the person the work
   is done for; <code>act.sub</code> is the agent acting now. Nested
   <code>act</code> claims record every agent so far, newest outermost. The
   act chain is the same agents as a list in call order, first agent first.</details>
6. Which component decides admission, and which one only enforces it?
   <details><summary>Answer</summary>The platform decides (AuthZEN evaluates
   the admission policy against the graph); the gateway asks and
   enforces.</details>
7. Your app agent has `Authorization` but not `Capture`. What happens when
   it tries to write a relationship, and why is that useful?
   <details><summary>Answer</summary>The platform refuses the call (401/403).
   A component that only makes decisions, like a gateway, can't change the
   graph even if it's compromised.</details>
8. When would you write with the Capture API, and when through a ContX IQ
   knowledge query?
   <details><summary>Answer</summary>Capture for trusted ingestion (sync
   jobs, pipelines): the permission is the authorization. A knowledge query
   when a person or agent writes on someone's behalf and a policy about that
   caller must allow it, limited to the node and relationship types the
   policy names.</details>
9. What's property metadata for? Give one field and how a decision could
   use it.
   <details><summary>Answer</summary>Facts about a value: its source,
   assurance level, verification time. A policy or query could accept a KYC
   status only with <code>assurance_level</code> 2 or higher.</details>
10. A token introspect has `perform_upsert: true` and a claims mapping. What
    does the platform do the first time it sees a valid token for someone not
    yet in the graph?
    <details><summary>Answer</summary>It creates a node of
    <code>ikg_node_type</code> with <code>external_id</code> = the token's
    <code>sub</code>, and writes the mapped claims onto it as
    properties.</details>
