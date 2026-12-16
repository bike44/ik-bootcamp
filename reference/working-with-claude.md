# Appendix: Working through the bootcamp with Claude

**Optional.** You can do every lab without an AI assistant. If you use
Claude (or another coding agent), IndyKite publishes a set of **agent
skills**. They teach the agent the IndyKite APIs: AuthZEN, ContX IQ,
Capture, KBAC policies, the MCP server, the Agent Gateway and the Intent
Agent. With them loaded, Claude can explain what you're looking at and help
you write requests.

- Repo: [github.com/indykite/skills](https://github.com/indykite/skills)
- Listing: [skills.sh/indykite](https://www.skills.sh/indykite)

## Two ground rules

1. **Predict first, then ask.** Most exercises in Labs 4–6 ask you to
   predict a result before you observe it. Write your prediction down
   *before* you involve Claude. Then use Claude to explain the gap between
   what you predicted and what happened. That's where the learning is.
2. **Keep secrets out of the chat.** Never paste anything from
   `shared-tenant.env` (your Auth0 tenant's client secrets, the demo
   password) or `secrets/indykite.env` into a chat. If you configure the
   skills below with an IndyKite credential, use your own app agent token:
   it only reaches your own projects.

## Install

The skills are tested in **Claude Code** and **Gemini CLI**.

**Option A: skills CLI (any supported agent)**

```bash
# all skills, for the current user
npx skills add indykite/skills -g

# or only the ones this bootcamp uses most, into Claude Code
npx skills add indykite/skills --skill indykite-agent-gateway --agent claude-code
npx skills add indykite/skills --skill indykite-intent-agent --agent claude-code
npx skills add indykite/skills --skill indykite-authzen-evaluation --agent claude-code
```

**Option B: Claude Code plugin (all skills at once)**

```text
/plugin marketplace add indykite/skills
/plugin install indykite-skills
```

The plugin asks for credentials at install time. All of them are optional,
so you can leave a value empty until a lab needs it.

| Prompt | Use | Lab |
| --- | --- | --- |
| API URL | `https://us.api.indykite.com` or `https://eu.api.indykite.com` | all |
| AppAgent token (`X-IK-ClientKey`) | `APP_TOKEN` of the project you're working in | 1, 3, 4–5 |
| Service Account token | `SA_TOKEN` from Lab 1. Only needed to *create* config | 1 |
| MCP server URL | `https://us.mcp.indykite.com` or `https://eu.mcp.indykite.com` | 5 |
| Project GID | The `PROJECT_ID` of the project you're working in | 5 |
| Intent Agent URL | Leave empty. The demos don't publish the Intent Agent to your host | – |
| User / delegation token | Leave empty. Paste one into a prompt only if an exercise needs it | – |

> ⚠️ **Two or three projects, each with its own app agent token.** Your
> Sandbox music project (Lab 1, optional), *IBAC Demo* (Labs 3–5) and
> *Intent Agent + IBAC Demo* (Lab 6) are
> separate projects, each with its own `APP_TOKEN`. When you switch labs,
> tell Claude which project you're in, or update the credential. An answer
> from the wrong project's graph is the most common source of confusion.

Skills don't always activate on their own. If Claude seems to ignore them,
name the skill in your prompt: *"Using the indykite-authzen-evaluation
skill, …"*.

## Which skills help where

| Lab | Skills | Good prompts |
| --- | --- | --- |
| 1: Sandbox | `indykite-authzen-evaluation`, `-evaluations`, `-search-resource`, `-search-subject`, `indykite-ciq-read`, `indykite-data-schema`, `indykite-authzen-kbac-policies` | "Read the data schema of my project and summarise the node types and relationships." · "Explain this KBAC policy in plain English: …" · "Write the AuthZEN request to check whether X can Y on Z." |
| 2: Auth0 | `indykite-ciq-whoami` | "How does the platform turn an Auth0 access token into a `Person` node? What has to match?" |
| 3: Fundamentals | `indykite-authzen-evaluation`, `-evaluations`, `-search-resource`, `-search-subject`, `indykite-ciq-read`, `indykite-capture-upsert-relationships`, `indykite-authzen-kbac-policies` | "Explain this KBAC policy in plain English: …" · "Write the AuthZEN evaluations body for these six questions." · "Why did this search return 6 invoices for Vivienne?" |
| 4: ibac-demo setup | `indykite-agent-gateway`, `indykite-mcp-server` | "What does `JARVIS_PROTECTED_AGENT_PROTOCOL: mcp` change about a gateway?" · "My `mcp-iag` returns 404. What should `MCP_SERVER_PATH` look like?" |
| 5: ibac-demo exercises | `indykite-authzen-search-resource` (Ex 1), `indykite-authzen-evaluation` (Ex 2), `indykite-mcp-server` (Ex 4), `indykite-authzen-kbac-policies` (Ex 5), capture skills (Ex 5), `indykite-intent-agent` (Ex 6), `indykite-audit-logs` (stretch) | "Walk me through the `person-can-reach-agent` Cypher line by line." · "I predicted Cashmere would be admitted and she wasn't. Which path is missing?" · "What would the Intent Agent return for 'show me my unpaid invoices' as Cashmere?" |
| 6: Intent + IBAC | `indykite-agent-gateway`, `indykite-intent-agent`, `indykite-authzen-list-policies`, `indykite-capture-upsert-relationships`, `indykite-capture-delete-relationships` | "Explain the seven steps the gateway runs for one A2A message." · "Why would an intent be AUTHORIZED at admission but still refused?" · "Build the Capture request that removes Percival's `CAN_TRIGGER` edge to `wf-trading-desk`." |

## Good uses, and less good ones

**Good**

- Explaining a policy, an audit record, a token's claims or an error after
  you've seen it.
- Drafting a Capture, AuthZEN or ContX IQ request body that you then read
  and run yourself.
- Debugging: paste a log excerpt (no secrets) and the step you're on.
- The stretch design exercise (S5): sketch a customer's graph and policies
  with Claude, then critique it.

**Less good**

- Asking Claude for an exercise's expected result before you've predicted
  it.
- Letting an agent edit the demos' `.env`, `token-service.yaml` or
  instant-stack's `.env` for you. You'll lose track of which value came
  from where, and that's what the troubleshooting page relies on.
- Treating Claude's answer about *your* graph as fact without checking the
  Data Explorer or the audit terminal. The demos change, and so can your
  data.

## Claude without the skills

The lab guides, the [cheat sheet](cheatsheet.md) and the
[troubleshooting](troubleshooting.md) page give Claude a lot of context on
their own. Attach the lab you're on to the conversation, and say which
project and which person you're logged in as.
