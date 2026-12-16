# Troubleshooting

Start every investigation with:

```bash
docker compose ps                         # what's unhealthy?
docker compose logs --tail 80 <service>   # why?
```

For login or token problems, run
`python3 $BOOTCAMP/scripts/verify_auth0.py $WORK/shared-tenant.env`.
It pinpoints most tenant problems. Then check your tenant's Auth0 logs
(**Monitoring → Logs** in the Auth0 dashboard) for login or `invalid_client`
errors.

## Login and tokens

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Login fails with *invalid client* / an id that isn't in the demo's `.env`, or a `.env` change (e.g. `IAG_IBAC_UNMAPPED`) never reaches the containers | Variables left in your shell from sourcing `shared-tenant.env` or a `.env` earlier. `docker compose` prefers shell variables over `.env` | `preflight.sh` lists them. Open a new terminal (or `unset` them), then `make down && make up` (Lab 4/4: `docker compose down && docker compose up -d --wait`) |
| You changed `.env` (or `fleet.json`) but nothing changes, even after a restart | The stack is running from a different developer-hub copy than the one you edited | `docker compose ls` shows each stack's folder (or run `preflight.sh`). Run `make down` there, then `make up` in `$HUB/a2a/...` |
| Auth0 says *Callback URL mismatch* | You opened `127.0.0.1:3300` | Use `http://localhost:3300` |
| Login works but the console has no usable token | Audience missing, or the app may not request it for users | Tenant owner: check **APIs → ibac-people / ibac-console → Application Access** |
| *Wrong email or password* | Old password, or the user is missing | Ask the tenant owner to re-run `setup_auth0.py --reset-passwords` |
| `401` "Access token not issued for this agent" | Token audience ≠ the gateway's expected audience | Lab 6 expects `ibac-people`, Lab 4 expects `ibac-console`. Check `AUTH0_*_AUDIENCE` in `.env` |
| `401` `invalid_client` at the IdP | Wrong gateway / Intent Agent client id or secret, or missing API grants | Re-copy from `shared-tenant.env`. Values must not have quotes or trailing spaces |
| `invalid_client` at the token exchange | `TOKEN_SERVICE_CLIENT_SECRET` ≠ the secret in `token-service.yaml` | Copy it again from the same `make keys` / helper run |

## Admission and policies

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `403` at admission **for everyone** | `AUTH0_SUB_*` in instant-stack's `.env` didn't match the client ids when you provisioned | Check the `Agent` nodes' `external_id` in the Data Explorer against `shared-tenant.env`. Provision again into a **fresh** instant-stack copy |
| `401` "ContX IQ whoami failed" | The person introspect (`auth0-people` / `auth0-person-introspect`) has the wrong issuer | `AUTH0_ISSUER` must be `https://<domain>/`, **with** the trailing slash. Fix it in the Hub, or re-provision |
| Admission NOT_AUTHORIZED for someone who should pass | The platform couldn't read `X-IK-Token`: the public JWK in the project ≠ the Token Service's key | Compare the `kid` from `curl …/.well-known/jwks.json` with the project's token-service Token Introspect (both commands are in Lab 4, Step 4). Re-provision with the right `TOKEN_SERVICE_PUBLIC_JWK` |
| A graph change isn't reflected | AuthZEN cache | Wait 30 seconds (`IAG_AUTHZEN_CACHE_TTL`) |
| All prompts refused, "policies unavailable" | No ACTIVE policy, or the app agent lacks permissions | Check provisioning output and the app agent's API permissions in the Hub |
| `403` despite AUTHORIZED | No skill covers the intent (IBAC) | Expected in some exercises. Check `x-coaz-mappings` |

## Intent Agent

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Every prompt "Unable to extract intent" right after provisioning | The data schema isn't persisted yet | Wait one minute |
| Intent Agent `401` | Its introspection client was refused, or wrong audience | Check `INTENT_INTROSPECT_*` and that the client is granted `ibac-agents` |
| `502` / `504` from the Intent Agent | Agent down or slow, or a bad Gemini key | `docker compose logs intent-agent`. Check `GEMINI_API_KEY`. |
| Gemini `429` / `RESOURCE_EXHAUSTED` | Free-tier rate limit | Wait about a minute. Send prompts more slowly, or use a paid key |
| `502` "cannot delegate with intent" | The Token Service image is older than the gateway | Use the **same release** for `AGENT_GATEWAY_IMAGE` and `TOKEN_SERVICE_IMAGE` |

## Containers

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| A gateway stays `unhealthy` | The agent card is unreadable, or the audit config is missing | Lab 6: run `make keys`, then `make up`. Lab 4: check `token-service/token-service.yaml` exists, and check the agent's logs |
| `no matching manifest for linux/arm64` / `exec format error` | arm64 host, amd64 image | Add `platform: linux/amd64` under `iag-base:` in the demo's `iag-base-docker.yaml` (Lab 6 Part C step 1, Lab 4 Step 4), and enable Rosetta in Docker Desktop |
| `pull access denied for intent-ibac-…` / `chatbot` / `*-agent` | Those images are built locally, not pulled | Run `make images` (Lab 6) or `make` (Lab 4) first. Then start with `make up` (Lab 6) or `docker compose up -d --wait` (Lab 4): don't run `docker compose pull` on its own |
| `manifest unknown` | The image tag doesn't exist | Use the tag from `.example.env` or from Docker Hub |
| `fill_env.py` says `TOKEN_SERVICE_PUBLIC_JWK` is missing from `ibac-demo-keys.out` | The key helper ran twice: the second run stopped (*token-service.yaml exists*) and emptied the file | `cd $HUB/a2a/ibac-demo && python3 $BOOTCAMP/scripts/gen_token_service_key.py --reprint > $WORK/ibac-demo-keys.out` (same key, nothing to re-provision) |
| Provisioning: `Create project: … Conflict`, then every other step fails (`… missing from env`, `Unprocessable Entity`, `401`) | A project with that name already exists in your organization (an earlier attempt), and this copy's `.env` has no `PROJECT_ID` for it | Delete the old project in the Hub (it may trust an old Token Service key). Then start the copy over: stop the instant-stack app, `cp .env.example .env`, rerun the lab's two `fill_env.py` commands, start the app again (it keeps old IDs in memory until restarted) and run **Provision everything** |
| Provisioning skips steps or says values are *already set*, but the project is gone | The copy's `.env` (and the running instant-stack app) still hold IDs from a deleted project | Start the copy over as in the row above: stop the app, `cp .env.example .env`, rerun the two `fill_env.py` commands, restart the app, provision |
| `port is already allocated` | The other lab is still running, or a local app is using the port | `make down` / `docker compose down` in the other demo. Or change `CONSOLE_PORT`, `TOKEN_SERVICE_HOST_PORT`, `IAG_*_PORT` (the console must stay on 3300 for the Auth0 callback) |
| Card edit not visible (Lab 6) | Card cache | 5 seconds (`IAG_A2A_CACHE_TTL`), plus restart the `agent-*` / `iag-*` services |
| No audit records from the gateways | Webhook key mismatch (Lab 6) | `AUDIT_WEBHOOK_API_KEY` must match `audit-config.yaml`. Both come from the same `make keys` run |

## ibac-demo specifics

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `mcp-iag` `404` or MCP errors | `MCP_SERVER_PATH` format | `/mcp/v1/gid:AAAA…`: `gid:` exactly once, not URL-encoded. `ANALYST_MCP_SERVER_URLS` uses the same path |
| Analyst fails to start / Drive errors | `ANALYST_MCP_SERVER_URLS` still lists `drive=` without the `drive` profile | Remove the `drive=…` entry |
| "Show me the invoices" does nothing | `ERP_TOOL_ENABLED` not `true`, or the `erp` profile is off | Set both, then `docker compose up -d` |
| Stock quote `424` | The quote service doesn't know the ticker, or it was asleep (first call about 10 s) | Use a real ticker such as `AAPL` or `META`, and retry once. Still `429` from Yahoo? The project predates `stock_quote_resolver.py`: see Lab 3, Part A |
| First prompt is slow | MCP sessions opening, schema fetch | Normal. It's warm after the first prompt |

## instant-stack

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Project creation fails (region / location error) on a US Sandbox | The dataset manifest says `europe-west1` | Set `"region": "us-east1"` in `data/<dataset>/manifest.json` of your instant-stack copy (Lab 6 Part B), then provision again |
| Provisioning "skips" everything | The `.env` already holds ids from another dataset | Use a separate instant-stack copy per dataset |
| Capture `401` "failed to evaluate API access" | The project is still stabilizing | The tool retries automatically. Wait, then run **Provision everything** again (it's idempotent) |
| A step fails on a placeholder | A `${…}` value is unset in `.env` (it becomes an empty string) | Fill in every `AUTH0_*` and `TOKEN_SERVICE_PUBLIC_JWK` value **before** provisioning |
| The dataset changed upstream (`git pull`) and you want your project to match, without deleting it | instant-stack skips items that already exist, so changed policies, queries or descriptions are never updated | Copy the new `data/<dataset>` into your instant-stack copy (and apply the region `sed` again). Stop the app, then `python3 $BOOTCAMP/scripts/instant_stack_reset_config.py <copy>/.env` (dry run) and `… --yes`: it deletes the policies, queries, resolvers, MCP server and token introspects the copy created, and removes their ids from `.env`. Restart the app and run **Provision everything** (skip existing). The project, app and `APP_TOKEN` stay, and the demo finds the explain queries by name, so its `.env` needs no change. (A `.env` from an older run that holds the query **ids** gets *explain query failed: 404* in the **why?** dialog: set `EXPLAIN_STAFF_QUERY_ID=explain-staff-workflow-access` and `EXPLAIN_DIRECT_QUERY_ID=explain-direct-workflow-access`, as in Lab 4, Step 3.) |
| IBAC on: *"Unable to extract intent… The model did not respond in time"* | The Intent Agent gives the LLM 3 seconds (`docker compose logs intent-agent`: *LLM call exceeded 3.0s*) | Send the prompt again; it's usually a slow moment or a slow network (phone tethering, busy venue Wi-Fi), not a quota problem (the log shows `200 OK` from Gemini). If it keeps happening, raise the limit: `python3 $BOOTCAMP/scripts/fill_env.py .env --set INTENT_LLM_TIMEOUT_SECONDS=8` in `a2a/ibac-demo` (the compose file maps it to the container's `LLM_TIMEOUT_SECONDS`), then `docker compose up -d --wait`. Same in `a2a/intent-ibac-gateway` (then `make down && make up`) |
| intent-ibac-gateway: `make up` fails, *console exited (3)*; `docker compose up --no-deps console` shows *Field required* / `https://<REGION>.api…` | The demo's `.env` is the unfilled template (re-copied from `.example.env`, or the folder was cleaned with `git clean -x` / re-cloned) | If `token-service/token-service.yaml` and `audit-config.yaml` still exist, refill only: Lab 6 A1's `fill_env`, A2's last line, B step 2, and remove the `*_IMAGE=` lines. Don't run `make keys` again unless those files are gone (a new key needs the new public JWK in the project) |
| `fill_env … --from $WORK/intent-ibac-keys.out`: *not found*, `MISSING TOKEN_SERVICE_CLIENT_SECRET` (or the same for `ibac-demo-keys.out`) | You generated the keys before the labs were renumbered: the files were `lab3-keys.out` (intent-ibac-gateway) and `lab4-keys.out` (ibac-demo) | `mv -n $WORK/lab3-keys.out $WORK/intent-ibac-keys.out` and `mv -n $WORK/lab4-keys.out $WORK/ibac-demo-keys.out`, then run the command again |
| `ik.py`: *…/instant-stack-ibac/.env: not found* or *needs URL_ENDPOINTS + APP_TOKEN* | Lab 3's instant-stack copy is elsewhere, or provisioning didn't finish | Point it at the right file with `--env` (or `IK_ENV=…`); if `APP_TOKEN` is missing, run **Provision everything** again (skip existing) |
| `ik.py` returns `HTTP 401` / `403` | Wrong credential for the project (an app agent token from another project), or the app agent lacks the API permission | Use the `.env` of the project you mean; the IBAC Demo project's app agent (`ibac-agent`) has Authorization, Capture and ContX IQ |
| Lab 3 `whoami` or `--token-file` calls: `401` / *token not accepted* | No token introspect matches the token's issuer **and** audience in this project (the IBAC Demo project trusts `ibac-console`; Lab 3 Part H adds `ibac-people`), or `AUTH0_ISSUER` lacks its trailing `/` | Check the token's `iss`/`aud` with `person_token.py … --claims`; get the token with the right `--audience` |
| Lab 3 configuration calls (`ik … --sa`): `409` / *already exists* | You ran the create step before (names are unique in a project) | Reuse the existing object: find its id in the Hub, `export` it, and carry on |
| Provisioning fails creating the project: limit reached / quota | A Sandbox organization holds two projects at a time | Delete one you don't need in the Hub (Lab 1's music project first). The course needs only IBAC Demo (Labs 3–5) and Intent Agent + IBAC Demo (Lab 6) |
