#!/usr/bin/env bash
# Lock the local alert server so phones can only listen, and give the box itself a publish token.
# Safe to run again. Token goes to /etc/bugout-brain/ntfy-token (root only).
set -euo pipefail
BOB_DIR="${BOB_DIR:-/opt/bugout-brain}"
CONF_DIR="${CONF_DIR:-/etc/bugout-brain}"
dc() { docker compose -f "$BOB_DIR/addons/compose.yaml" --env-file "$BOB_DIR/addons/versions.env" --profile core "$@"; }
mkdir -p "$CONF_DIR"
for _ in $(seq 1 30); do dc exec -T ntfy ntfy user list >/dev/null 2>&1 && break; sleep 1; done
users="$(dc exec -T ntfy ntfy user list 2>&1 || true)"
if ! grep -q '^user bob' <<<"$users"; then
  NTFY_PASSWORD="$(head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32)"
  dc exec -T -e NTFY_PASSWORD="$NTFY_PASSWORD" ntfy ntfy user add --role=admin bob >/dev/null
fi
if [[ ! -s "$CONF_DIR/ntfy-token" ]]; then
  dc exec -T ntfy ntfy token add bob | grep -oE 'tk_[A-Za-z0-9]+' > "$CONF_DIR/ntfy-token"
  chmod 600 "$CONF_DIR/ntfy-token"
fi
echo "ntfy ready: phones subscribe at http://<box>:8101/bugout-brain ; only this box can publish."
