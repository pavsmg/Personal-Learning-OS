#!/bin/sh
# Clone the vault on first start, then fast-forward it every
# SYNC_INTERVAL seconds. The clone is never edited here: a pull that
# can't fast-forward is reported and retried, never forced.
set -u
: "${VAULT_REPO:?set VAULT_REPO, e.g. git@github.com:owner/repo.git}"
INTERVAL="${SYNC_INTERVAL:-900}"
export GIT_SSH_COMMAND="ssh -i /run/secrets/deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=/etc/ssh/ssh_known_hosts"

if [ ! -d /vault/.git ]; then
  echo "cloning the vault"
  git clone --quiet "$VAULT_REPO" /vault || { echo "clone failed"; exit 1; }
fi
while true; do
  if git -C /vault pull --quiet --ff-only; then
    echo "$(date -u +%FT%TZ) vault at $(git -C /vault log -1 --format=%h)"
  else
    echo "$(date -u +%FT%TZ) pull failed; retrying in ${INTERVAL}s"
  fi
  sleep "$INTERVAL"
done
