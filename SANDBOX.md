# Create your IndyKite Sandbox

You need your own IndyKite **organization** with a **service account**. The
labs use its credential to build each demo's project from a script. This takes
about 15 minutes, and comes from Part A of Lab 1 and the
[Sandbox quick start guide](https://developer.indykite.com/guides/guide-sandbox).

Have your course environment loaded first (`source bootcamp/scripts/env.sh`
from your course folder).

## 1. Sign up and create the organization

1. Open the Hub for your region, <https://us.hub.indykite.com> or
   <https://eu.hub.indykite.com>, and sign up with your work email.
2. Name your organization. For the graph database, choose **IndyKite-hosted**
   (you can't change this later).
3. When asked how much to set up, choose either:
   - **Create**: a service account, plus a **music** project with sample data you can explore
     (Lab 1 Part B). Download the service account credential when the Hub offers it (step 2.2).
   - **Skip**: only the organization. Then create the service account yourself (step 2).

   > ⚠️ A Sandbox holds **two projects** at a time, and the course needs both:
   > Lab 3 creates **IBAC Demo** and Lab 6 creates **Intent Agent + IBAC Demo**.
   > Keep the music project as long as you like, but **delete it before the course**
   > (in the Hub: open the project, **Project settings → Delete**). The ready check
   > reminds you while any project is left.

4. **Make a note of your sandbox ID** (under **Organization** in the left
   nav). Your instructor can use it to join your sandbox and help you.

## 2. Create a service account

1. With **Create**, the Hub made one for you: skip to 2. With **Skip**, open
   **Service accounts → Create** and give it a role that can manage projects.
2. **Download its credential straight away.** The Hub offers it for only
   about 30 seconds and never shows it again.

## 3. Save three values

The labs read them from `secrets/indykite.env` in your course folder (the
ready check put your Gemini key there too). Move the download there, then add
the values. Change the file name, region and organization id to yours:

```bash
mkdir -p "$WORK/secrets" && chmod 700 "$WORK/secrets"
mv ~/Downloads/service-account-credential.json "$WORK/secrets/"
echo 'URL_ENDPOINTS=https://us.api.indykite.com' >> "$WORK/secrets/indykite.env"   # eu.hub → https://eu.api.indykite.com
echo 'ORGANIZATION_ID=gid:...' >> "$WORK/secrets/indykite.env"                     # Organization → Settings → ID
echo "SA_TOKEN=$(jq -r .token "$WORK/secrets/service-account-credential.json")" >> "$WORK/secrets/indykite.env"
chmod 600 "$WORK/secrets/"*
```

The last `echo` copies the token from the download into the file, so it never
appears on screen. Keep the key names exactly as they are.

| Value | Where it comes from | If you lose it |
| --- | --- | --- |
| `URL_ENDPOINTS` | Your Hub's region: `us.hub` → `us.api`, `eu.hub` → `eu.api` | Look at the Hub's address |
| `ORGANIZATION_ID` | **Organization** (left nav) → **Settings** → **ID** | Look it up again |
| `SA_TOKEN` | The `token` field of the credential you downloaded | Create a new credential under **Service accounts** |

`SA_TOKEN` can change everything in your organization. **Never commit it or
paste it into a chat.**

## 4. Check it

```bash
bash bootcamp/scripts/ready_check.sh
```

The section *Your IndyKite Sandbox* uses the token to list your
organization's projects and names any it finds. It changes nothing. It passes
when the token works, and warns you to delete any project (such as the music
one) before the course.
