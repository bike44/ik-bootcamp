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

```bash
mkdir -p ~/ik-bootcamp && cd ~/ik-bootcamp
git clone https://github.com/indykite/developer-hub.git
git clone https://github.com/bike44/ik-bootcamp.git bootcamp
```

## 3. Set your shell up, then run the ready check

```bash
bash ~/ik-bootcamp/bootcamp/scripts/install_profile.sh
```

This adds a few lines to your `~/.zshrc` (or `~/.bashrc`) so every terminal knows where the course and developer-hub live. Open a **new terminal** afterwards, then:


```bash
bash ~/ik-bootcamp/bootcamp/scripts/ready_check.sh
```

It takes about a minute: it starts a small test container, checks for the
Claude desktop app (and asks the `claude` command one question, if you have it), checks your Gemini key against Google, and checks the repositories,
tools and network. It never prints a secret.

**You're done when it ends with `READY`.** It saves a summary without
secrets to `~/ik-bootcamp/ready-check.txt`. Send that file to your instructor,
whether it says READY or not.

If it says **NOT READY**, it lists what to fix. Fix it and run it again. Warnings
are fine, but mention them. One warning is a manual step: open the desktop
app's **Code** tab on the bootcamp folder and ask *"What is this folder?"*.
If Claude answers, you're set.

> Different folders? Clone anywhere you like, then run `install_profile.sh` from
> there: it records the folders it finds. The labs are added to this repo before the day.
