# Course check

Fifteen questions across the whole bootcamp. Answer them on your own first,
in a sentence or two, then open the answers. If you miss one, the lab in
brackets covers it. An instructor can use them as a closing discussion.

1. An application needs to know whether Vivienne may view invoice
   `inv-cb-007`. Which API does it call, with which credential, and what
   does it send? *(Lab 3)*
   <details><summary>Answer</summary>AuthZEN evaluation
   (<code>POST /access/v1/evaluation</code>) with the app agent credential in
   <code>X-IK-ClientKey</code>, sending subject (Person, her
   <code>external_id</code>), action (<code>CAN_VIEW</code>) and resource
   (Invoice, <code>inv-cb-007</code>).</details>
2. Vivienne can't see Cookie's invoices. Give one change that would let her,
   and say what *doesn't* need to change. *(Lab 3, Lab 5 Ex 5)*
   <details><summary>Answer</summary>Add a graph edge that creates the path a
   policy matches, for example Vivienne <code>WORKS_IN</code> Trading. No
   policy, code, configuration or restart changes.</details>
3. The ERP returns 6 rows to Vivienne and 9 to Millicent for the same prompt.
   Which call makes the difference, and where does it run? *(Lab 3, Lab 5 Ex 1)*
   <details><summary>Answer</summary>AuthZEN <code>search/resource</code> for
   <code>CAN_VIEW</code> on <code>Invoice</code>. The ERP's MCP server runs it
   before any SQL and uses the ids as its <code>WHERE</code> clause.</details>
4. What two identities does a delegation token carry, and what is the act
   chain? *(Lab 3, Lab 5 Ex 3)*
   <details><summary>Answer</summary>The person (<code>sub</code>) and the
   agent acting now (<code>act.sub</code>), with earlier agents nested inside
   <code>act</code> (newest outermost). The act chain is the same agents
   as a list in call order, first agent first.</details>
5. Why can't someone skip the orchestrator and call the retriever's gateway
   directly with a valid person token? *(Lab 3, Lab 5 Ex 5)*
   <details><summary>Answer</summary>Admission requires the act chain to
   equal a workflow's <code>INVOKES</code> path that the person can trigger.
   <code>[retriever]</code> alone matches no workflow, so AuthZEN says
   no.</details>
6. Two people reach the same MCP server through the same agent and see
   different tools. Which check is that, and what decides it?
   *(Lab 5 Ex 4)*
   <details><summary>Answer</summary>The capability check at the MCP
   gateway. AuthZEN decides, from the graph (the workflow's <code>HAS</code>
   edges) and the <em>Person can use tool</em> policy; the gateway filters the
   tool list to the permitted set.</details>
7. Marmaduke is refused at `analyst-iag`. Is that an admission or a data
   refusal, and how is it fixed without a deployment? *(Lab 5 Ex 5)*
   <details><summary>Answer</summary>Admission: no workflow he can trigger has
   that chain. <code>CAN_TRIGGER</code> edges to the ERP workflows, written
   with the Capture API, fix it; deleting them undoes it.</details>
8. With intent on, a staff member's *"Show me the invoices"* passes every
   check and returns no rows. What happened? *(Lab 3 Part F, Lab 5 Ex 6)*
   <details><summary>Answer</summary>The Intent Agent chose
   <code>VIEW_INVOICE</code>, the customer-only action, instead of
   <code>CAN_VIEW</code>. The intent was valid but narrower than what the
   person meant, so the search found nothing for a staff member.</details>
9. Who decides what a prompt means, and can that component grant access?
   *(Lab 3 Part J, Lab 6)*
   <details><summary>Answer</summary>The Intent Agent (an LLM) turns the prompt
   into evaluations. It can't grant anything: the platform still decides each
   evaluation against the graph, and the gateway enforces.</details>
10. A person is admitted to the Trading Desk but gets `403` for a prompt.
    Name a cause that has nothing to do with the person. *(Lab 6 Part F)*
    <details><summary>Answer</summary>Coverage: no skill on the agent's card
    declares the intent's action (its COAZ mappings), so the gateway refuses
    the message even though admission passed.</details>
11. What does `IBAC_UNMAPPED=deny` change, and when does it change
    nothing? *(Lab 5 Ex 6, Lab 6 Part F)*
    <details><summary>Answer</summary>Skills or tools without COAZ mappings no
    longer cover every intent, so a refusal moves to the gateway in front of
    them. It changes nothing when the prompt has no intent at all: the gateway
    answers before it compares anything.</details>
12. A customer asks: "We already have an API gateway. Why do we need this?"
    Answer in three sentences. *(all labs)*
    <details><summary>Answer</summary>An API gateway checks <em>who</em> calls
    an endpoint; it doesn't know on whose behalf an agent acts, or what the
    person is allowed to reach through a chain of agents. The Agent Gateway
    checks the person, the chain and the intent on every hop, and the
    decisions come from your data in the graph, not from rules in each
    service. When access changes, you change an edge, and every agent and
    tool follows.</details>
13. A sync job and a gateway both use the same app agent
    credential. What's the risk, and what would you change? *(Lab 3 Part B)*
    <details><summary>Answer</summary>The gateway then holds
    <code>Capture</code>, so a compromised gateway could rewrite the graph,
    and with it every permission. Give each component its own app agent with
    only the API permissions it needs (the gateway: <code>Authorization</code>
    and <code>ContXIQ</code>).</details>
14. A support agent records a refund decision from the console. Which API
    should write it, and what makes that safe? *(Lab 3 Part G)*
    <details><summary>Answer</summary>A ContX IQ knowledge query run with the
    person's token. Its policy checks the caller (department, ticket
    assignment) and limits the write to the allowed node and relationship
    types. Capture would skip both checks.</details>
15. A customer's users log in with their own identity provider. What do you
    configure so the platform trusts those tokens, and what happens on a new
    user's first call? *(Lab 3 Part H)*
    <details><summary>Answer</summary>A token introspect: issuer and audience
    to match, signature validation, the node type <code>sub</code> maps to,
    and a claims mapping. With <code>perform_upsert</code>, the first valid
    token creates the user's node with the mapped claims.</details>

## Before you go

Send your instructor `bootcamp-feedback.md` from your course folder, the same
way you sent `ready-check.txt`. `/bootcamp-feedback` in Claude adds to it.
It holds no secrets, and nothing is sent automatically. No file? A few
lines in a message work too.
