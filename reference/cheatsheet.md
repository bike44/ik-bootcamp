# Cheat sheet

Every prediction in Labs 3–6 can be answered from this sheet. The Hub's Data
Explorer shows one node at a time: use it to see a path you already know
about, not to collect facts or count things.

## Logins

Every person logs in with their email and the `DEMO_PASSWORD` you chose
when you set up your Auth0 tenant (it's in `shared-tenant.env`).

To find someone in the Hub's Data Explorer, search the attribute `username`
for their first name in lower case (`marmaduke`). Labs 3 and 6 add the
usernames to the dataset before provisioning. In the Labs 3–5 project you
can also search `firstname`, capitalised (`Marmaduke`); Lab 6's dataset has
no `firstname`. `external_id` is still the Auth0 id, and logins still use
the email.

### The cast, as modelled in `ibac` (Labs 4–5)

| Person | Email | Title | Works in | Customer | Age | Parent of | Direct `CAN_TRIGGER` | Also in Lab 6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Millicent Contextsworth | `millicent@contextsworth.com` | CSR 2 | support, trading | – | 44 | Tokenina | wf1, wf3, wf3-console, wf-drive* | ✓ |
| Vivienne Boardroom | `vivienne@boardroom.com` | Customer Service Supervisor | support | – | 46 | Synergy, Quarterly-Returns | – | ✓ |
| Cookie Malhotra | `cookie@malhotra.com` | Trader | trading | cust-cookie | 46 | Cashmere | – | ✓ |
| Preston Capitalworth | `preston@capitalworth.com` | Private Banker | private | – | 49 | Synergy, Quarterly-Returns | – | ✓ |
| Mild Concern | `mild@concern.com` | Risk Analyst | risk | – | 47 | – | – | ✓ |
| BetaTest McAllister | `betatest@mcallister.com` | QA Lead | tech | – | 29 | – | – | ✓ |
| ApiCall Jackson-Lee | `apicall@jacksonlee.com` | Integration Engineer | tech | – | 45 | – | – | ✓ |
| Marmaduke Doomington | `marmaduke@doomington.com` | Operations Officer | ops | cust-marmaduke | 51 | Berengar, Humperdinck (minors) | wf1 | ✓ |
| Bambi Stardust | `bambi@stardust.com` | | – | cust-bambi | 36 | – | – | ✓ |
| Cashmere WiFi Malhotra | `cashmere.wifi@malhotra.com` | | – | cust-cashmere | 20 | – | – | ✓ |
| Cornelius Pickleworth | `cornelius@pickleworth.com` | | – | cust-cornelius | 14 (minor) | – | – | |
| Eustorgio Rodriguez | `eustorgio@rodriguez.com` | | – | cust-eustorgio | 15 (minor) | – | – | |
| Tokenina Contextsworth | `tokenina@contextsworth.com` | | – | cust-tokenina | 11 (minor) | – | – | |
| Berengar Doomington | `berengar@doomington.com` | | – | cust-berengar | 14 (minor) | – | – | |
| Humperdinck Doomington | `humperdinck@doomington.com` | | – | cust-humperdinck | 15 (minor) | – | – | |
| Synergy Maximillian Capitalworth | `synergy.maximillian@capitalworth.com` | | – | cust-synergy | 17 (minor) | – | – | ✓ |
| Quarterly-Returns Capitalworth | `quarterlyreturns@capitalworth.com` | | – | cust-quarterly | 17 (minor) | – | – | |
| Percival Contextsworth | `percival@contextsworth.com` | | – | – | 47 | Tokenina | – | ✓ |
| Harshvardhan Malhotra | `harshvardhan@malhotra.com` | | – | – | 48 | Cashmere | – | ✓ |
| Mortimer, Wilfred Pickleworth | `mortimer@` / `wilfred@pickleworth.com` | | – | – | | Cornelius | – | Mortimer ✓ |
| Beulah Doomington | `beulah@doomington.com` | | – | – | 38 | Berengar, Humperdinck | – | |
| Filogonio, Petronila Rodriguez | `filogonio@` / `petronila@rodriguez.com` | | – | – | 46 | Eustorgio | – | |
| Major Issue | `major@issue.com` | | – | – | 50 | – | – | |
| Murong Feixue Tianyu | `murong.feixue@tianyu.com` | | – | – | 37 | – | – | |

### Auth0 ids

Every person's `external_id` is their Auth0 id, the same in both datasets
and in every learner's tenant. The **why?** graph and some cards show
people only by this id.

| Person | Auth0 id | Person | Auth0 id |
| --- | --- | --- | --- |
| Millicent | `auth0\|69c410bfb501d3a02bd01ea2` | Wilfred | `auth0\|69c4e83e0e9ee78af8a1d863` |
| Vivienne | `auth0\|69c40d640ba356c7db9f8c8d` | Beulah | `auth0\|69c4d4884fccfa890876e0a9` |
| Cookie | `auth0\|69c3ec26b8338328f1511c88` | Berengar | `auth0\|69c44ee97dc076f0d05f0280` |
| Preston | `auth0\|69c40e7a92e98aebbeafe223` | Humperdinck | `auth0\|69c470355a23140537489495` |
| Mild Concern | `auth0\|69c408f6e7fb3585804a7077` | Percival | `auth0\|6aee627c0299bcfe815aba43` |
| BetaTest | `auth0\|69c40c7b92e98aebbeafe019` | Tokenina | `auth0\|69c4e616c7f64bc45838a6b1` |
| ApiCall | `auth0\|69c40e05815a0ecf477c134b` | Filogonio | `auth0\|69c49d081321b6f2eb673142` |
| Marmaduke | `auth0\|69c4129b0ba356c7db9f91ab` | Petronila | `auth0\|69c4bc0581602191ddbf2a90` |
| Bambi | `auth0\|69c407f3b501d3a02bd0151e` | Harshvardhan | `auth0\|6aee62c9f745e80a6c6d0455` |
| Cornelius | `auth0\|69c3ee8cb9ed562744ff9326` | Synergy | `auth0\|69c46a11e52080654279b72c` |
| Eustorgio | `auth0\|69c41000db4ea22197e9cbf2` | Quarterly-Returns | `auth0\|69c4556700bdb8e2f628d381` |
| Cashmere | `auth0\|69c413eab4187d1438819098` | Major Issue | `auth0\|69c468a50f049ba11497a5f5` |
| Mortimer | `auth0\|69c4a309ce3b6c018d65332a` | Murong Feixue | `auth0\|69c4e2e5139001432a0a9ffb` |

Lab 6's dataset (`intent-ibac`) models some of these people differently:
see [Lab 6: who reaches which agent](#lab-6-who-reaches-which-agent-intent-ibac).
The datasets are separate projects. Always explain a decision from the
graph of the project you're running.

## Departments and workflows (`ibac`)

| Department | Who works there | `CAN_TRIGGER` | `SERVES` | Other edges |
| --- | --- | --- | --- | --- |
| support (Customer Support) | Millicent, Vivienne | wf1, wf2, wf-erp*, wf-crm | Bambi, Cornelius, Eustorgio, Marmaduke, Berengar, Tokenina, Humperdinck, Synergy, Quarterly-Returns | `CAN_ACCESS` the folder `cs_policy` |
| trading (Trading) | Millicent, Cookie | wf1, wf-erp*, wf-crm | Cookie, Cashmere | `CAN_RETRIEVE` the stock quote; `CAN_ACCESS` core banking |
| ops (Business Operations) | Marmaduke | – | – | – |
| private (Private Banking) | Preston | – | – | – |
| risk (Risk Management) | Mild Concern | – | – | – |
| tech (Global Tech) | BetaTest, ApiCall | – | – | – |

No one works in the rest of the org chart (exec, governance, …). Customers
can't trigger anything in `ibac`: `IS_CUSTOMER` isn't a path to a workflow.

| Workflow | Agent chain | Who can trigger it |
| --- | --- | --- |
| `wf1` | orchestrator → retriever → mcp | support, trading; Millicent and Marmaduke directly |
| `wf2` | orchestrator → weather → mcp (the mcp hop for HQ weather) | support |
| `wf3` / `wf3-console` | analyst → mcp / orchestrator → analyst → mcp | Millicent only (directly) |
| `wf-erp` / `-analyst` / `-console` | erp / analyst → erp / orchestrator → analyst → erp | support, trading |
| `wf-drive*` | the same three shapes for Drive | Millicent only (directly) |
| `wf-crm` | orchestrator → crm | support, trading |

**Admission** (`person-can-reach-agent`): a person reaches an agent when a
workflow they can trigger has exactly the chain in the token. For example,
at the analyst's gateway the chain `[orchestrator, analyst]` needs
`wf-erp-console`, `wf3-console` or `wf-drive-console`.

## Customers and invoices (`ibac`)

Nine invoices. Use this to predict invoice decisions and searches: the Data
Explorer shows one node at a time, so counting there is easy to get wrong.

| Invoice | Customer (person) | Status | Served by | Guardians |
| --- | --- | --- | --- | --- |
| `inv-cb-001` | `cust-bambi` (Bambi) | open | support | – |
| `inv-cb-002` | `cust-bambi` (Bambi) | open | support | – |
| `inv-cb-003` | `cust-cornelius` (Cornelius, a minor) | paid | support | Mortimer, Wilfred |
| `inv-cb-004` | `cust-eustorgio` (Eustorgio, a minor) | open | support | Filogonio, Petronila |
| `inv-cb-005` | `cust-marmaduke` (Marmaduke) | overdue | support | – |
| `inv-cb-006` | `cust-berengar` (Berengar, a minor) | open | support | Marmaduke, Beulah |
| `inv-cb-007` | `cust-cookie` (Cookie) | paid | trading | – |
| `inv-cb-008` | `cust-cookie` (Cookie) | open | trading | – |
| `inv-cb-009` | `cust-cashmere` (Cashmere, 20: an adult) | open | trading | – |

**Guardians** are the parents of a minor customer. Support also serves
Tokenina, Humperdinck, Synergy and Quarterly-Returns, who have no invoices.

So `CAN_VIEW` on an invoice goes to: everyone who works in the department
that serves it, the customer, and the customer's guardians.

### The invoice policies

| In the Hub | Policy | Action | Who it matches |
| --- | --- | --- | --- |
| Staff can view invoice | `staff-can-view-invoice` | `CAN_VIEW` | works in a department that serves the customer |
| Customer sees own invoice | `customer-own-invoice` | `CAN_VIEW` (and `VIEW_INVOICE` after Lab 3's tidy-up) | the customer |
| Guardian sees a minor child's invoice | `guardian-can-view-dependent-invoice` | `CAN_VIEW` | a parent of a minor customer |
| Views invoice | `customer-views-invoice` | `VIEW_INVOICE` | the customer (switched off in Lab 3's tidy-up) |
| Views unpaid invoice | `customer-views-unpaid-invoice` | `VIEW_UNPAID_INVOICE` | the customer, only for invoices with status `open` |

Staff never get `VIEW_INVOICE` or `VIEW_UNPAID_INVOICE`. AuthZEN says only
*whether* a policy matched, never which one.

## Households and managers (`ibac`)

*Get My Family* returns the caller's spouse or partner, their children (with
age group), and the accounts of children who are minors. *Get Self* returns
the caller's department, manager and customer record.

| Adults | Linked by | Children |
| --- | --- | --- |
| Millicent, Percival | `MARRIED_TO` | Tokenina (11, minor) |
| Vivienne, Preston | `CO_PARENTS` | Synergy, Quarterly-Returns (both 17, minors) |
| Cookie, Harshvardhan | `MARRIED_TO` | Cashmere (20, adult) |
| Marmaduke, Beulah | `MARRIED_TO` | Berengar (14), Humperdinck (15), both minors |
| Mortimer, Wilfred | `MARRIED_TO` | Cornelius (14, minor) |
| Filogonio, Petronila | `MARRIED_TO` | Eustorgio (15, minor) |
| Mild Concern, Major Issue | `PARTNERS` | – |
| Bambi, Murong Feixue | `PARTNERS` | – |

Managers: Millicent and Cookie `REPORTS_TO` Vivienne. No one else has a
manager in the graph.

## Documents, tickets and live data (`ibac`)

| Node | What matters |
| --- | --- |
| `cs_policy` (Folder) | Holds `refund_policy`, `discount_policy` and `kyc_policy`. Support `CAN_ACCESS` it, so support staff reach these documents; trading doesn't |
| `ticket_001` | Cashmere's (`acc_cashmere_cc`), assigned to support. Closed by `decision_001`: Vivienne's, an exception to `refund_policy` |
| `ticket_002` | Cookie's (`acc_cookie_cc`), assigned to support. Open until you record a decision in Lab 3, Part G2 |
| `sys_canbank_core` (System) | Trading `CAN_ACCESS` it |
| `stock_quote` (Quote) | Trading `CAN_RETRIEVE` it, so only trading staff get a price. `price` is a data reference (resolver `stock-quote`, needs a `ticker`) |
| `hq_weather` | `location`, `latitude`, `longitude` are stored (London). `current` and `units` are data references (resolvers `weather`, `weather-units`) |

## Lab 6: who reaches which agent (`intent-ibac`)

A separate project with 14 people. Who works where:

- **Millicent**: support and trading.
- **Vivienne**: support, plus a direct `CAN_TRIGGER` to `wf-support-desk-lead`, which adds the `case-decisions` skill.
- **Percival**: support. (In `ibac`, he works nowhere.)
- **Harshvardhan**: trading. (In `ibac`, he works nowhere.)
- Trading `CAN_RETRIEVE` the stock quote, as in `ibac`, so only trading staff are allowed `GET_PRICE` on it.
- **Customers**: Bambi, Marmaduke, Synergy, Cookie and Cashmere. Cookie is a customer *only* here, not a trader. Her accounts are `acc_rebecca_chequing`, `acc_rebecca_investing` and `acc_rebecca_cc`.

Admission walks `WORKS_IN|IS_CUSTOMER|CAN_TRIGGER`, so a customer *can*
reach an agent here: every `cust-*` node `CAN_TRIGGER wf-billing`.

| Agent (port) | Workflow | Who reaches it | Skill → intents it covers (COAZ mappings) |
| --- | --- | --- | --- |
| Trading Desk (9901) | `wf-trading-desk` | trading: Millicent, Harshvardhan | `quote-lookup` → `GET_PRICE`, `CAN_RETRIEVE` on `Quote`; `core-banking` → `CAN_LIST_CUSTOMER`, `CAN_ACCESS_CUSTOMER` on `Customer` |
| Support Desk (9902) | `wf-support-desk` | support: Millicent, Vivienne, Percival | `policy-library` → `CAN_ACCESS` on `Folder`, `CAN_ACCESS_FOLDER_DOCUMENT` on `Document`; `customer-360` → `CAN_VIEW` on `Invoice`, `CAN_LIST_CUSTOMER` on `Customer`; `case-decisions` (Vivienne only) → `VIEW_TICKET_DECISION` on `Decision` |
| Billing (9903) | `wf-billing` | the customers | `my-invoices` → `VIEW_INVOICE`, `VIEW_UNPAID_INVOICE` on `Invoice`; `my-accounts` → `OWNS`, `VIEW_BALANCE` on `Account` (and tiers, categories) |
| People Directory (9904) | `wf-people-directory` | support, trading | `org-chart` → `REPORTS_TO`, `CAN_QUERY_USER` on `Person`; `WORKS_IN` on `Department` |
| Workflow Runner (9905) | `wf-workflow-runner` | support, trading | `run-workflow` → `CAN_TRIGGER` on `Workflow` |
| Weather (9906) | `wf-weather` | support, trading | `forecast` → no mappings: under `IAG_IBAC_UNMAPPED=allow` it covers every intent, under `deny` none |

An intent no skill covers is refused **after** admission (`403`). A
prompt with no intent at all (*"hello"*) is answered by the gateway.

**Second hop:** the Support Desk agent `INVOKES` Billing and People
Directory, so through `wf-support-desk` a support person reaches them as
the chain `[support-desk, billing]`, but only with the skills that
workflow offers there (Billing: `my-invoices`, `my-accounts`; People
Directory: `org-chart`). The older workflows (`wf1`, `wf-erp*`, …) are also
in this dataset, but they invoke agents Lab 6 doesn't run.

## Ports

| Lab 6: intent-ibac-gateway | | Labs 4–5: ibac-demo | |
| --- | --- | --- | --- |
| console | 3300 | console | 3300 |
| token-service | 8302 | token-service | 9102 |
| trading-desk | 9901 | orchestrator-iag | 9881 |
| support-desk | 9902 | retriever-iag | 9882 |
| billing | 9903 | weather-iag | 9884 |
| people-directory | 9904 | analyst-iag | 9885 |
| workflow-runner | 9905 | mcp-iag | 9886 |
| weather | 9906 | erp-mcp-iag | 9889 |
| instant-stack | 5000 | instant-stack | 5000 |

## Tokens

| Token | Issuer | `aud` | `sub` | Where you see it |
| --- | --- | --- | --- | --- |
| Person (Lab 6) | Auth0 | `ibac-people` | `auth0\|…` | Console → gateway `Authorization` |
| Person (Labs 4–5) | Auth0 | `ibac-console` | `auth0\|…` | Console → gateway → agents (`Authorization`) |
| Gateway actor token | Auth0 (client credentials) | `ibac-agents` | `<client_id>@clients` | Gateway → Token Service |
| Gateway → Intent Agent | Auth0 | `intent_agent` | `<client_id>@clients` | Gateway → Intent Agent |
| Delegation (Lab 6) | Token Service | `intent-ibac-agents` | the person | `X-IK-Token`. `act` = chain, `act.intent` |
| Delegation (Labs 4–5) | Token Service | `ibac-console` | the person | `X-IK-Token`. 5 min TTL |

## AuthZEN requests

All `POST`, with the app agent credential. Leave out an `id` (or the action)
to search for it. Examples: [Lab 3, Part D](../labs/lab-3-fundamentals.md#authzen-at-a-glance).

| Endpoint | Body | Answer |
| --- | --- | --- |
| `/access/v1/evaluation` | `subject` + `action` + `resource`, each with its `id` | `{"decision": true}` |
| `/access/v1/evaluations` | defaults (`subject`, `action`) + `evaluations: [ … ]`; entries override them | `{"evaluations": [{"decision": …}, …]}`, in order |
| `/access/v1/search/resource` | resource with `type` only | `{"results": [{"type", "id"}, …]}` |
| `/access/v1/search/subject` | subject with `type` only | `{"results": [{"type", "id"}, …]}` |
| `/access/v1/search/action` | no `action` | `{"results": [{"name"}, …]}` |

## Handy commands

```bash
# decode a token
python3 $BOOTCAMP/scripts/decode_jwt.py "<jwt>"
# a gateway's public card
curl -s http://127.0.0.1:9901/.well-known/agent-card.json | jq .

# token service keys (Lab 6 / Lab 4)
curl -s http://127.0.0.1:8302/.well-known/jwks.json | jq .
curl -s http://localhost:9102/.well-known/jwks.json | jq .

# logs
docker compose logs -f --tail 50 <service>
docker compose ps
```

## Glossary

| Term | Meaning |
| --- | --- |
| IKG | Identity Knowledge Graph: nodes + relationships, written with the Capture API |
| KBAC | Knowledge-Based Access Control: policies as graph paths (Cypher conditions) |
| Data reference | A property with `external_value` instead of `value`: it names an **external data resolver** (an HTTP call) that fills it when a query or a `2.0-kbac` policy needs it. Never stored in the graph (`hq_weather`, `stock_quote`; Lab 3 G4) |
| AuthZEN | OpenID standard authorization API (`evaluation`, `evaluations`, `search/resource`) |
| Token binding | When a request carries a person's token, the platform answers only about that person: the subject is the token's `sub`. An agent acting for Millicent can't ask about Vivienne, even with her id (Lab 3 G1; Lab 5 Ex 2) |
| ContX IQ (CIQ) | Policy-guarded knowledge queries (`get-self`, `get-my-family`, …) |
| IAG | IndyKite Agent Gateway: the proxy in front of every A2A agent / MCP server |
| ITS | IndyKite Token Service: RFC 8693 token exchange that issues the delegation token |
| IBAC | Intent-Based Access Control: the prompt's intent is checked against the agent's declared skills |
| `x-coaz-mappings` (COAZ mappings) | Coarse authorization: the per-skill declaration on an agent card of the subject type, resource type and actions it serves. A skill matches an intent on types; ids are checked later |
| `$ik_token.act_chain` | The delegation chain, oldest hop first, as policies see it |
| Admission | "May this person reach *this* agent over *this* chain?" (`CAN_TRIGGER` on `Agent`) |
| Capability check | "Which tools/skills may this person use at this agent, in this workflow?" (`CAN_USE`) |
