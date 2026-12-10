# Setup: a 15-minute ready check

The bootcamp starts with everything running in parallel, so four things must
already work on your laptop. Set them up, run the ready check, and send the
result to your instructor **by the day before**.

## 1. Install

| What | How | Notes |
| --- | --- | --- |
| **Docker Desktop** | <https://www.docker.com/products/docker-desktop/> | Settings → Resources → **Memory: 8 GB or more**. Apple Silicon: Settings → General → **Use Rosetta for x86_64/amd64 emulation**. Corporate laptops sometimes block Docker or Docker Hub: find out now. |
| **The Claude desktop app** | <https://claude.com/download> | Sign in, then open the **Code** tab once and choose the bootcamp folder. The Code tab *is* Claude Code: your plan must include it (Pro, Max, Team or Enterprise). The `claude` terminal command is optional. |
| **A Gemini API key** | <https://aistudio.google.com/apikey> | Free tier is fine. The ready check asks for it (hidden) and stores it safely. |
| **Command-line tools** | macOS: `xcode-select --install`, then `brew install jq uv` | `git`, `make`, `curl`, `openssl` and `python3` are usually there already. |

## 2. Get the two repositories

Put them **anywhere you like**, side by side in one folder. This guide calls that folder your *course folder*; `~/ik-bootcamp` is a good choice, and a path without spaces avoids surprises.

```bash
mkdir -p ~/ik-bootcamp && cd ~/ik-bootcamp     # or any folder you prefer
git clone https://github.com/indykite/developer-hub.git
git clone https://github.com/bike44/ik-bootcamp.git bootcamp
```

Already have a developer-hub clone somewhere else? Skip its clone and tell the course where it is (next step), but run the demos from one copy only.

## 3. Load the course environment, then run the ready check

From inside your course folder:

```bash
source bootcamp/scripts/env.sh        # already have developer-hub elsewhere?  export HUB=/path/to/developer-hub  first
bash bootcamp/scripts/ready_check.sh
```

`env.sh` works out where it lives and sets three variables the labs use: `BOOTCAMP` (the course), `WORK` (the folder that holds it) and `HUB` (developer-hub). It doesn't edit your shell profile or write any files. **Run the `source` line, with that clone's path, at the start of every terminal you use for the course.** Claude does this for itself when you work in the Code tab.

It takes about a minute: it starts a small test container, checks for the
Claude desktop app (and asks the `claude` command one question, if you have it), checks your Gemini key against Google, and checks the repositories,
tools and network. It never prints a secret.

**You're done when it ends with `READY`.** It saves a summary without
secrets to `ready-check.txt` in your course folder (the script prints the path). Send that file to your instructor,
whether it says READY or not.

If it says **NOT READY**, it lists what to fix. Fix it and run it again. Warnings
are fine, but mention them. One warning is a manual step: open the desktop
app's **Code** tab on the bootcamp folder and ask *"What is this folder?"*.
If Claude answers, you're set.
