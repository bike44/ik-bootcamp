# Setup before the course

Allow about an hour. The course starts straight into the labs, so your laptop,
your IndyKite Sandbox and your Auth0 tenant must already work. Set them up, run
the ready check at the end, and send the result to your instructor **by the day before**.

## 1. Install

| What | How | Notes |
| --- | --- | --- |
| **Docker Desktop** | <https://www.docker.com/products/docker-desktop/> | Settings → Resources → **Memory: 8 GB or more**. Apple Silicon: Settings → General → **Use Rosetta for x86_64/amd64 emulation**. Corporate laptops sometimes block Docker or Docker Hub: find out now. |
| **The Claude desktop app** | <https://claude.com/download> | Sign in, then open the **Code** tab once and choose the bootcamp folder. The Code tab *is* Claude Code: your plan must include it (Pro, Max, Team or Enterprise). The `claude` terminal command is optional. |
| **An IndyKite Sandbox** | <https://us.hub.indykite.com> (or eu) | Free. You create it in step 4; about 15 minutes. |
| **An Auth0 account** | <https://auth0.com/signup> | Free. You create your own tenant in step 5; it takes about 30 minutes. |
| **A Gemini API key** | <https://aistudio.google.com/apikey> | Free tier is fine. The ready check asks for it (hidden) and stores it safely. |
| **Command-line tools** | macOS: `xcode-select --install`, then `brew install jq uv` | `git`, `make`, `curl`, `openssl` and `python3` are usually there already. |

## 2. Get the two repositories

Pick **any folder you like** for the course. This guide calls that folder your *course folder*; `~/ik-bootcamp` is a good choice, and a path without spaces avoids surprises.

```bash
mkdir -p ~/ik-bootcamp && cd ~/ik-bootcamp     # or any folder you prefer
git clone https://github.com/indykite/developer-hub.git
git clone https://github.com/bike44/ik-bootcamp.git bootcamp
```

Keep everything for the course in this one folder: `developer-hub` and `bootcamp` side by side, with the course's other files (your Auth0 tenant file, secrets, generated keys) alongside them. Already have a developer-hub clone elsewhere? Clone a fresh one here anyway: the labs run the demos from this copy only.

## 3. Load the course environment

From inside your course folder:

```bash
source bootcamp/scripts/env.sh
```

`env.sh` works out where it lives and sets three variables the labs use: `BOOTCAMP` (the course), `WORK` (the folder that holds it) and `HUB` (developer-hub). It doesn't edit your shell profile or write any files. **Run the `source` line, with that clone's path, at the start of every terminal you use for the course.** Claude does this for itself when you work in the Code tab.

## 4. Create your IndyKite Sandbox

Follow **[SANDBOX.md](SANDBOX.md)**. About 15 minutes: an organization, a service account, and three values saved in your course folder's `secrets/indykite.env`.

## 5. Create your Auth0 tenant

Follow **[AUTH0.md](AUTH0.md)**. It takes about 30 minutes: a free tenant, one app by hand, then a script that creates everything else and saves `shared-tenant.env` in your course folder.

## 6. Run the ready check

```bash
bash bootcamp/scripts/ready_check.sh
```

It takes about a minute: it starts a small test container, checks for the
Claude desktop app (and asks the `claude` command one question, if you have it), checks your Gemini key against Google, checks the repositories,
tools and network, and tests your IndyKite Sandbox and Auth0 tenant. It never prints a secret.

**You're done when it ends with `READY`.** It saves a summary without
secrets to `ready-check.txt` in your course folder (the script prints the path). Send that file to your instructor,
whether it says READY or not.

If it says **NOT READY**, it lists what to fix. Fix it and run it again. Warnings
are fine, but mention them. One warning is a manual step: open the desktop
app's **Code** tab on the bootcamp folder and ask *"What is this folder?"*.
If Claude answers, you're set.
