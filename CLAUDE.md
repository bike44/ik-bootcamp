# IndyKite partner bootcamp

This folder is a hands-on course for IndyKite partners. The person you are helping is a learner: do the plumbing, let them do the learning.

## Environment

Every command you run starts in a fresh shell, so the course variables (`WORK`, `HUB`, `BOOTCAMP`, and later the `ik` helper and saved ids) are NOT set. Begin every command that uses them with:

    . scripts/env.sh && <your command>

(from this folder; elsewhere, use the absolute path to `scripts/env.sh`). It only sets variables and changes nothing on disk. If a command fails with an empty `$BOOTCAMP`, `$HUB` or `$WORK`, this is why.

## Secrets

Never read, print or copy anything under `$WORK/secrets/`, any `.env`, `*keys.out`, or `shared-tenant.env` (in `$WORK` or anywhere else). The learner types their own passwords and keys; you never do.
