# Lab 0: Workstation setup and pre-flight checks

**Time:** 30–45 minutes. Do this **before** the instructor intro if you can.
Docker problems are the most common blocker, and they take the longest to
fix.

**By the end you can:**

- run the pre-flight check and read its result;
- explain what `$WORK`, `$HUB` and `$BOOTCAMP` point to, and why secrets stay in `$WORK`;
- start the image downloads the later labs need.

## You need

| Item | Why | Notes |
| --- | --- | --- |
| Docker Desktop (or Docker Engine) with **Compose v2** | Every lab runs as a compose stack | Give Docker **8 GB+ RAM**. ibac-demo runs about 20 containers. |
| `git`, `make`, `curl` | Clone, build, test | macOS: `xcode-select --install` |
| Python **3.14**, plus `pipenv` **or** `uv` | instant-stack and the music app (their Pipfile requires 3.14), and the helper scripts | macOS: `brew install python@3.14 pipenv` (or `uv`). Elsewhere: install Python 3.14, then `pipx install pipenv`, or install uv |
| `cryptography` (Python package) | Lab 3's key helper | **With uv:** nothing to install, because `uv run` fetches it. **Without uv:** install it in a virtual environment: `python3 -m venv $WORK/.venv && $WORK/.venv/bin/pip install cryptography` |
| A browser, plus a private window | You'll log in as two people at once | |
| A **Google Gemini API key** | The Intent Agent and the ibac-demo agents use Gemini | See [SETUP.md](../SETUP.md). The ready check stores it in `$WORK/secrets/indykite.env` as `GEMINI_API_KEY`. |
| `shared-tenant.env` | Your Auth0 tenant's values | Saved in your course folder by the setup script in [AUTH0.md](../AUTH0.md). Keep it secret. |
| `jq`, `openssl` | Reading and building JSON, generating random secrets | macOS: `brew install jq` (`openssl` is already there) |

**python3 or uv.** Every `python3 $BOOTCAMP/…` command also runs as
`uv run $BOOTCAMP/…`. Where uv needs a different command, the lab shows it
under `# or with uv:`. See [Conventions](../README.md#conventions).

### Apple Silicon (M1–M4)

The IndyKite images (`agent-gateway`, `token-service`) are `linux/amd64`.
They run under Rosetta emulation:

- Docker Desktop → Settings → General → enable **Use Rosetta for x86/amd64
  emulation**.
- Lab 4 tells you where to add `platform: linux/amd64`.

## Steps

1. Set the three folders the labs refer to. Add them to your shell profile
   so every new terminal has them (`~/.zshrc` on macOS, `~/.bashrc` on most
   Linux):

   ```bash
   cat >> ~/.zshrc <<'EOF'
   # IndyKite bootcamp
   setopt interactivecomments                 # lets pasted '# ...' lines be comments in zsh
   export WORK=~/ik-bootcamp                  # your course folder: secrets, copies, generated keys
   export HUB=$WORK/developer-hub             # your clone of indykite/developer-hub
   export BOOTCAMP=~/ik-bootcamp/bootcamp     # where this course is; change it if it's elsewhere
   EOF
   source ~/.zshrc
   ```

   On bash, write to `~/.bashrc` and leave out the `setopt` line (bash
   already treats pasted `#` lines as comments).

   Every lab uses `$WORK`, `$HUB` and `$BOOTCAMP`, so you can put the folders
   anywhere.

   > ⚠️ Already have a developer-hub clone from another project? Either set
   > `HUB` to it or use the new one, but run the demos from one copy only.
   > A stack started from another copy ignores edits under `$HUB`, silently.
   > `preflight.sh` warns when a demo stack runs from outside `$HUB`.

2. Create the course folder, clone the repo, and save the shared tenant
   file. The demos change often, so the course uses the `developer-hub`
   commit it was tested with (the README's **Tested with** line).

   ```bash
   mkdir -p $WORK && git clone https://github.com/indykite/developer-hub.git $HUB
   git -C $HUB checkout -B bootcamp 2f343f2e7e1179fdbd7cf4bf04ab587f095fbe53   # the tested commit
   cp ~/Downloads/shared-tenant.env $WORK/shared-tenant.env
   chmod 600 $WORK/shared-tenant.env
   ```

   If the tenant is ever set up again, you'll get a new `shared-tenant.env`.
   Copy it over this one: the old client ids stop working.

3. Run the pre-flight check:

   ```bash
   bash $BOOTCAMP/scripts/preflight.sh $WORK/shared-tenant.env
   ```

   **Checkpoint ✅**: `0 failures`. Warnings are fine if you understand them.
   The last line under **Shared tenant** must say
   `OK Auth0 client credentials for Trading Desk`.

4. Pre-pull the big images while you do Lab 1. This saves 10+ minutes later.
   The demos pin exact versions in their compose files (there's no `latest`
   tag), so read them from there:

   ```bash
   for img in $(cat $HUB/a2a/ibac-demo/*.yaml $HUB/a2a/intent-ibac-gateway/*.yaml 2>/dev/null | grep -o 'indykite/[a-z-]*:[0-9][0-9.]*' | sort -u); do
     echo "pulling $img"
     case $img in
       */intent-agent:*) docker pull "$img" ;;
       *) docker pull --platform linux/amd64 "$img" ;;
     esac
   done
   ```

   The gateway and Token Service images are `linux/amd64` only, so
   `--platform` is needed on Apple Silicon and harmless elsewhere. Skipping
   this step is fine: the first start in Lab 4 fetches the same images, it
   just takes longer. Lab 6 uses the same versions.

## Think 💭

- The pre-flight check got a token for an agent ("Trading Desk") with nothing
  but a client id and secret. What's in that token's `sub`? (You'll check in
  Lab 2.)

## Review questions

1. Why do the labs keep secrets in `$WORK` and never in `$BOOTCAMP` or `$HUB`?
   <details><summary>Answer</summary><code>$BOOTCAMP</code> and
   <code>$HUB</code> are shared or version-controlled folders; anything in
   them can end up in a commit, a zip or a screen share. <code>$WORK</code>
   is yours alone.</details>
2. The pre-flight check warns about a shell variable such as
   `IAG_IBAC_UNMAPPED`. Why does that matter?
   <details><summary>Answer</summary>Docker Compose prefers a variable set in
   your shell over the value in the demo's <code>.env</code>, so the stack
   silently runs with the wrong setting.</details>
3. Why pre-pull the images from the compose files instead of a `latest` tag?
   <details><summary>Answer</summary>The demos pin exact versions (there is
   no <code>latest</code>), and the gateway and Token Service must be the same
   release. Reading the pins from the compose files pulls exactly what the
   stacks will run.</details>
