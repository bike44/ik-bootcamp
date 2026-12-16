# Lab 1: IndyKite Sandbox

**Time:** 30–45 minutes
**Source:** [Sandbox quick start guide](https://developer.indykite.com/guides/guide-sandbox)

## Goal

Get your own IndyKite organization with a working environment. Then learn the
building blocks you'll use all day: the graph, KBAC policies, AuthZEN,
ContX IQ, and the two kinds of credentials.

**By the end you can:**

- find your organization id, service account and region endpoint in the Hub;
- explain the difference between a service-account token (configuration)
  and an app agent credential (runtime);
- load a dataset with instant-stack and find its nodes in the Data Explorer.

## What you'll have at the end

**Required for the rest of the bootcamp:**

- Your own **organization**, with a **service account** credential (for
  configuration, sent as `Authorization: Bearer …`).
- Three values you'll reuse in Labs 3–6: `ORGANIZATION_ID`, `SA_TOKEN`,
  and your region's `URL_ENDPOINTS`. Labs 3 and 6 create one project each
  (a Sandbox holds **two** at a time), so they need nothing else from this
  lab.

**Optional, for Part B only (deleted at the end of this lab):** a sandbox
**project** with an Identity
Knowledge Graph, an **application agent** credential (for runtime calls, sent
as `X-IK-ClientKey`), a Token Introspect, an MCP server configuration, and
KBAC and ContX IQ policies. You get these if you choose **Create** in step 3.

## Part A: Create the sandbox (15 min)

Follow **Sandbox environment → Step 1** in the
[guide](https://developer.indykite.com/guides/guide-sandbox):

1. Go to the Hub for your region: `https://us.hub.indykite.com` or
   `https://eu.hub.indykite.com`. Sign up with your work email.
2. Name your organization. Choose **IndyKite-hosted** for the graph
   database.

   > ⚠️ You can't change the hosting choice later. Choose IndyKite-hosted
   > unless your instructor says otherwise.

3. Choose how much to set up:
   - **Create** (recommended) provisions the full sandbox environment: a
     service account, a project with the music dataset, and an application
     agent.
   - **Skip** creates only the organization. Then create a service account
     yourself: **Service accounts → Create**, with a role that can manage
     projects, and download its credential.

   If you already have an organization, use it. You only need a service
   account in it.

   > ⚠️ **A Sandbox organization holds only two projects at a time.** The
   > course needs both slots: Lab 3 creates **IBAC Demo** and Lab 6 creates
   > **Intent Agent + IBAC Demo**. **Create** uses one slot for the music
   > project, so you'll delete it at the end of this lab (see *Clean-up*).
   > **Skip** avoids that, at the cost of Part B. An existing organization
   > that already has projects needs two free slots too.
4. **Download the credentials right away.** The Hub only offers them for a
   short time (about 30 seconds):
   - the **service account** credential (always), and
   - the **application agent** credential (only with **Create**).

   Save them in `$WORK/secrets/` (`chmod 700` the folder).
5. With **Create**, wait up to 5 minutes for the environment to become
   operational.
6. **Make a note of your sandbox ID.** You can also find it later under
   **Organization** in the left nav. Others can use it to join your sandbox:
   a colleague pairing with you, or your instructor helping you debug.

**Checkpoint ✅**: In the Hub you can see your organization and a service
account, and your sandbox ID is written down. With **Create**, you also see
one project, and an application with an application agent.

Record these values in `$WORK/secrets/indykite.env`. You'll paste
them into instant-stack in Labs 3 and 6.

```dotenv
# The API for your Hub's region: us.hub → us.api, eu.hub → eu.api
URL_ENDPOINTS=https://us.api.indykite.com

# Hub → Organization (left nav) → Settings → ID
ORGANIZATION_ID=

# SA_TOKEN: added by the command below
```

Then add `SA_TOKEN`, the `token` field of the service account credential
JSON you downloaded in step 4. Copy it straight from the download into the
file, so it never appears on screen. Adjust the file name to match your download:

```bash
mv ~/Downloads/service-account-credential.json $WORK/secrets/
echo "SA_TOKEN=$(jq -r .token $WORK/secrets/service-account-credential.json)" >> $WORK/secrets/indykite.env
chmod 600 $WORK/secrets/*
```

If you'd rather paste it by hand, `jq -r .token <file>` prints it.

| Value | Where to find it | If you lost it |
| --- | --- | --- |
| `URL_ENDPOINTS` | The region of the Hub you signed up on | Check the Hub's URL: `us.hub…` or `eu.hub…` |
| `ORGANIZATION_ID` | **Organization** in the left nav → **Settings** → **ID** | It's always there; just look it up again |
| `SA_TOKEN` | The `token` field of the service account credential JSON from step 4 | Credentials can't be shown again. Create a new one under **Service accounts** and download it |

Labs 3–6 read these values from this file, so keep the key names exactly
as they are.

## Part B: Load and explore the music data (30–40 min)

> **Needs the sandbox project** (step 3, **Create**). If you chose **Skip**,
> skip this part. You'll run AuthZEN decisions in Lab 3 instead.
>
> You'll tour the Hub properly in Lab 4, once the demo data is loaded. Here,
> just use the **Data Explorer** to look up what the forms return.

The sandbox project starts **empty**: **Create** sets up its configuration
(the application agent, Token Introspect, KBAC and ContX IQ policies), but
not the data. You load the **music dataset** (about 16k nodes and 31k
relationships) yourself. The `music` app in the repo does that, and gives
every request a form, so you can explore without writing code. You can also
use the Postman collection
from the [music dataset tutorial](https://developer.indykite.com/guides/guide-sandbox)
if you prefer Postman.

```bash
cd $HUB/music
cat > .env <<EOF
URL_ENDPOINTS=https://us.api.indykite.com
SA_TOKEN=<your SA token>
ORGANIZATION_ID=<your org id>
PROJECT_ID=<your sandbox project id from the Hub>
APP_TOKEN=<your application agent credential token>
EOF
pipenv install && pipenv run flask run

# or with uv:
# uv run --no-project --python 3.14 --with-requirements $BOOTCAMP/scripts/flask-apps-requirements.txt flask run
```

1. Open `http://127.0.0.1:5000`. Click **Backfill .env**. It looks up your
   sandbox's configurations by name and saves their ids. Nothing is changed
   on the platform.
2. Click **Provision Everything** and run it with **Skip existing** ticked
   (the default) to load the music data. Steps whose
   configuration already exists are skipped, so in practice it captures the
   nodes and relationships. Expect several minutes.

   **Checkpoint ✅**: the Data Explorer now shows artists, tracks, people and
   venues.
3. Open the **AuthZEN** evaluation forms (`/api_authzen/evaluate`, then
   `/evaluate2`, …). Run three of them. For each one, write down the
   subject, action, resource and the decision.
4. Find one evaluation that returns **false**. In the Data Explorer, find
   the relationship that would have to exist for it to return **true**.
5. Open a **ContX IQ execute** form that runs as `_Application` (no user
   token needed) and run it. Compare the query's Cypher-like pattern with
   what you see in the Data Explorer.

**Checkpoint ✅**: You have one `true` and one `false` AuthZEN decision, and
you can explain the `false` one by pointing at the graph.

## Service accounts automate your environment

A service account is how you configure IndyKite **from code** instead of by
clicking in the Hub. With one service account credential, a script can
create a whole environment: a project, its application and application
agent, Token Introspects, KBAC and ContX IQ policies, and the data. You can
do that through the Config API, the Terraform provider, or a tool built on
them.

You'll rely on this in Labs 3 and 6. instant-stack takes your `SA_TOKEN` and
`ORGANIZATION_ID` and builds each demo's project from scratch in a few
minutes, with nothing clicked in the Hub. The same approach lets you
stamp out identical environments for each customer, or rebuild one from a
CI pipeline.

## Check your understanding

Short answers are enough. Each answer is hidden until you open it.

1. What does an IndyKite **organization** contain?
   <details><summary>Answer</summary>Service accounts and projects. Each
   project holds an Identity Knowledge Graph, applications, application
   agents and the project's configuration.</details>
2. What's a **service account** for?
   <details><summary>Answer</summary>Configuring the platform: creating and
   changing projects, applications, agents, policies and other configuration,
   usually from a script, Terraform or a CI pipeline. It isn't used for
   runtime decisions.</details>
3. How does a service account authenticate to the API?
   <details><summary>Answer</summary>With its credential token as a bearer
   token: `Authorization: Bearer <SA_TOKEN>`.</details>
4. What does an application use at **runtime**, for captures, ContX IQ
   queries and authorization decisions, and how is it sent?
   <details><summary>Answer</summary>An application agent credential, sent
   in the `X-IK-ClientKey` header.</details>
5. Your service account credential download is lost. Can you get it back?
   <details><summary>Answer</summary>No. The Hub shows a credential only
   once. Create a new credential for the service account, and delete the old
   one if it might have leaked.</details>
6. In Labs 3 and 6, a script builds a complete project for each demo. Which
   two values from this lab make that possible?
   <details><summary>Answer</summary>`SA_TOKEN` (the service account
   credential, which is allowed to create projects) and `ORGANIZATION_ID`
   (where to create them), plus `URL_ENDPOINTS` for the region.</details>
7. What is the **sandbox ID** for?
   <details><summary>Answer</summary>Others can use it to join your sandbox,
   for example a colleague pairing with you, or your instructor helping you
   debug.</details>
8. You chose **Skip** at sign-up. What's the least you need before Lab 3?
   <details><summary>Answer</summary>An organization with a service account
   and its credential. Lab 3 creates its own project.</details>

## Clean-up

1. Stop the Flask app with `Ctrl+C`.
2. **If you chose Create, delete the music project now.** A Sandbox
   organization holds two projects at a time, and Labs 3 and 6 need both.
   In the Hub, open the project, then **Project settings → Delete**. Keep
   the organization and the service account: every later lab uses them.

**Checkpoint ✅**: the Hub's **Projects** page is empty (or shows only
projects you can delete). Provisioning in Lab 3 fails with a limit error
otherwise.

> Want to keep exploring the music data? Do it before you delete, or
> recreate the project after the course.
