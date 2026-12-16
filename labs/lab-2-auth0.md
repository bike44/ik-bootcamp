# Lab 2: Your Auth0 tenant: people and agents

**Time:** 40 minutes

## Goal

Understand the two kinds of identity the gateways see, and where each
value from `shared-tenant.env` ends up.

**By the end you can:**

- get a person's token and an agent's token, and decode both;
- tell a person (`auth0|…`) from an agent (`…@clients`) by the token's `sub`;
- say which Auth0 audience each demo expects, and why;
- find where each value from `shared-tenant.env` goes in later labs.

You set up your own Auth0 tenant before the day ([AUTH0.md](../AUTH0.md)),
and `setup_auth0.py` wrote its values to `$WORK/shared-tenant.env`. (The
file keeps its old name from when a class shared one tenant, but it's yours
alone.) Every learner's tenant has the same people and agents, with the same
names, but it's a separate tenant: its own domain, its own signing keys, its
own client ids. The labs only need `shared-tenant.env`; the Auth0 dashboard
is there if you want to look around.

## The model

| Identity | In Auth0 | Token `sub` | In the IndyKite graph |
| --- | --- | --- | --- |
| A **person** (Millicent, Vivienne, …) | A database user, created with the same fixed id in every learner's tenant | `auth0\|69c410bf…` | `Person` node, `external_id = auth0\|69c410bf…` (already in the dataset) |
| An **agent gateway** (Trading Desk, Orchestrator, …) | A Machine-to-Machine application; Auth0 picks its client id, so it differs per tenant | `<client_id>@clients` | `Agent` node, `external_id = <client_id>@clients` (substituted at provisioning from `AUTH0_SUB_<AGENT>`) |

Audiences (APIs) in the tenant:

| Audience | Used by | Lab |
| --- | --- | --- |
| `ibac-people` | A person's token in **intent-ibac-gateway** | 6 |
| `ibac-console` | A person's token, and every delegation, in **ibac-demo** (and Lab 3) | 3–5 |
| `ibac-agents` | A gateway's own (actor) token | 4–6 |
| `intent_agent` | The token a gateway presents to the Intent Agent | 5–6 |

Why two audiences for people? A token's `aud` says which API it's for.
Each demo's project trusts tokens only for an exact issuer **and** audience
(you'll set one up in Lab 3, Part H), so Millicent's `ibac-people` token from
the intent-ibac-gateway console can't be replayed against ibac-demo, and the
other way round. Part A shows the same idea for agents: Auth0 won't even
issue an agent app a token for a people audience.

## Part A: Get an agent token (10 min)

```bash
(
  set -a; . $WORK/shared-tenant.env; set +a

  TOKEN=$(curl -s https://$AUTH0_DOMAIN/oauth/token -H 'content-type: application/json' -d "{
    \"grant_type\":\"client_credentials\",
    \"client_id\":\"$TRADING_DESK_IDP_CLIENT_ID\",
    \"client_secret\":\"$TRADING_DESK_IDP_CLIENT_SECRET\",
    \"audience\":\"ibac-agents\"}" | jq -r .access_token)

  python3 $BOOTCAMP/scripts/decode_jwt.py "$TOKEN"
)
```

The parentheses run this in a subshell, so the tenant's values don't stay in
your terminal afterwards. That matters: `docker compose` prefers variables
from your shell over a demo's `.env`. A leftover `CONSOLE_IDP_CLIENT_ID`, for
example, would quietly override the demo's own.

**Checkpoint ✅**:

- `sub` is `"<TRADING_DESK_IDP_CLIENT_ID>@clients"`
- `aud` is `"ibac-agents"`
- `iss` is `"https://<AUTH0_DOMAIN>/"`. Note the **trailing slash**. It
  matters in Labs 4 and 5.

Try the same request with `"audience":"ibac-people"`. What happens, and why?
(Hint: the agent apps aren't granted that API.)

<details><summary>What you should see</summary>

No token: `TOKEN` is `null`, so the decode fails. Run the `curl` without
`| jq -r .access_token` to see Auth0's reply: `"error": "access_denied"`,
saying the client isn't authorized for that API. An audience is granted per
application, and only the people's apps have the people audiences.
</details>

## Part B: Get a person's token (10 min)

People don't have a client secret. They log in in a browser, and the app
gets their token through the **Authorization Code flow with PKCE**. Both demo
consoles work this way. The `person_token.py` helper runs the same flow from
your terminal:

1. It opens the Auth0 login page, with the person's email filled in.
2. You log in with the demo password.
3. Auth0 redirects to `http://localhost:8400/callback`, where the script is
   listening, with a one-time **code**.
4. The script exchanges the code for an access token, and proves it started
   the login by sending the **code verifier** that matches the challenge it
   sent in step 1. That's PKCE.

```bash
python3 $BOOTCAMP/scripts/person_token.py millicent --claims
```

**Checkpoint ✅**: the claims show

- `sub`: `"auth0|69c410bfb501d3a02bd01ea2"`, Millicent's `Person` node in
  the graph;
- `aud`: `"ibac-people"`, plus Auth0's `userinfo` URL, because you asked for
  `openid`;
- `azp`: the Console app's client id, the app she logged in through;
- the same `iss` as the agent token.

Compare it with the agent token from Part A. Same issuer, but a different
kind of subject. There's no `email` claim either: the platform identifies
her by `sub` alone.

Use it in later labs without printing it:

```bash
TOKEN=$(python3 $BOOTCAMP/scripts/person_token.py millicent)                            # Lab 6 (ibac-people)
TOKEN=$(python3 $BOOTCAMP/scripts/person_token.py vivienne --audience ibac-console)   # Labs 4–5
```

> Why not just send a username and password from the terminal? That
> "password grant" is legacy, and OAuth 2.1 drops it: the app would see the
> password, and it can't support MFA or single sign-on. PKCE keeps the
> password in the identity provider's own login page.

## Part C: Look at the keys (5 min)

```bash
curl -s https://$AUTH0_DOMAIN/.well-known/jwks.json | jq '.keys[] | {kid, alg, use}'
```

Three different components validate Auth0 tokens **offline** against this
JWKS: the auth0-bridge, the Token Service, and the IndyKite platform (via
Token Introspect). None of them calls Auth0 per request. Each one is set up
with **your** tenant's issuer and checks signatures against **your**
tenant's keys, so it rejects a token from any other tenant, even a genuine
one for an agent with the same name.

## Part D: Meet the people (10 min)

Every demo person logs in with their dataset email and the
`DEMO_PASSWORD` you chose when you set up your tenant. Open [the cheat sheet](../reference/cheatsheet.md) and find:

- someone who works in **two** departments,
- a **parent of a minor**,
- someone who is **both** staff and a customer.

You'll use all three in Lab 5.

## Part E: Where each value goes (5 min)

Read this table now and come back to it in Labs 4 and 5:

| `shared-tenant.env` value | intent-ibac-gateway `.env` | ibac-demo `.env` | instant-stack `.env` |
| --- | --- | --- | --- |
| `AUTH0_DOMAIN` | `AUTH0_DOMAIN` | `AUTH0_DOMAIN` | – |
| `AUTH0_ISSUER` | – | – | `AUTH0_ISSUER` |
| `CONSOLE_IDP_*` / `CHATBOT_IDP_*` | `CONSOLE_IDP_*` | `CHATBOT_IDP_*` | – |
| Gateway `<PREFIX>_IDP_*` | the 6 intent-ibac gateways | the 6 ibac-demo gateways (Drive and CRM have none) | – |
| `INTENT_INTROSPECT_*` | ✓ | ✓ | – |
| `AUTH0_SUB_*` | – | – | ✓ (before provisioning) |

## Think 💭

- Your Millicent has the same `sub` as every other learner's, but your
  Trading Desk doesn't. Why the difference, and what does it protect?
- None of the components in Part C calls Auth0 per request. What does that
  buy you, and what does it cost if a token has to stop working before it
  expires?

## Review questions

1. What's in an agent token's `sub`, and which graph node does it match?
   <details><summary>Answer</summary><code>&lt;client_id&gt;@clients</code>. It
   matches the <code>Agent</code> node with that <code>external_id</code>,
   which instant-stack wrote from <code>AUTH0_SUB_&lt;AGENT&gt;</code>.</details>
2. Every learner's Millicent has the same `sub`, but each learner's Trading
   Desk has a different one. Why? And could another learner's Trading Desk
   token get a decision from your setup?
   <details><summary>Answer</summary>People are created with fixed ids that
   match the <code>Person</code> nodes already in the dataset. Agents are
   applications, and Auth0 picks their client ids, so instant-stack writes
   <em>your</em> <code>AUTH0_SUB_*</code> values into your graph when it
   provisions. Another learner's token comes from their tenant: a different
   <code>iss</code> and different signing keys. Everything in your setup
   trusts only your tenant (Part C), so the token is rejected, and your graph
   has no <code>Agent</code> node with their client id anyway.</details>
3. Why does ibac-demo use the `ibac-console` audience and intent-ibac-gateway
   `ibac-people`?
   <details><summary>Answer</summary>Each demo's gateways and token
   introspects accept only their own audience, so a token minted for one demo
   can't be replayed against the other.</details>
4. Why does `person_token.py` log Millicent in through the browser with PKCE
   instead of sending her email and password to Auth0 from the terminal?
   <details><summary>Answer</summary>Sending the password (the "password
   grant") is legacy, and OAuth 2.1 drops it: the app would see the
   password, and it can't support MFA or single sign-on. With PKCE the
   password stays in Auth0's own login page, and the code verifier proves
   that whoever redeems the one-time code is who started the login.</details>
