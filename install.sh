#!/usr/bin/env bash
# Bugout Brain installer: Project N.O.M.A.D. + Bugout Brain add-ons on a Debian/Ubuntu machine.
#
#   curl -fsSL https://raw.githubusercontent.com/beausterling/bugout-brain/main/install.sh -o install.sh
#   sudo bash install.sh                 # NOMAD + core add-ons
#   sudo BOB_PROFILES="core records voice" bash install.sh
#   sudo bash install.sh --kit           # also: hostname "brain", hotspot + QR card (how our kits are built)
#   bash install.sh --dry-run            # print the steps, change nothing
set -euo pipefail

REPO="beausterling/bugout-brain"
BOB_DIR="/opt/bugout-brain"
DATA_DIR="/srv/bugout-brain"
CONF_DIR="/etc/bugout-brain"
NOMAD_DIR="/opt/project-nomad"
NOMAD_INSTALLER="https://raw.githubusercontent.com/Crosstalk-Solutions/project-nomad/refs/heads/main/install/install_nomad.sh"
PROFILES="${BOB_PROFILES:-core}"
KIT=0
DRY=0
for arg in "$@"; do
  case "$arg" in
    --kit) KIT=1 ;;
    --dry-run) DRY=1 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

say() { printf '\n\033[1;33m#\033[0m %s\n' "$*"; }
run() { if [[ $DRY -eq 1 ]]; then echo "  would run: $*"; else "$@"; fi; }

say "Bugout Brain installer (profiles: $PROFILES, kit mode: $KIT, dry run: $DRY)"
if [[ $DRY -eq 0 && $EUID -ne 0 ]]; then echo "Run with sudo." >&2; exit 1; fi
if [[ $DRY -eq 0 ]] && ! grep -qiE 'debian|ubuntu' /etc/os-release 2>/dev/null; then
  echo "Bugout Brain needs a Debian-based OS (Ubuntu 26.04 LTS recommended), like Project NOMAD." >&2; exit 1
fi

say "1/6 Project N.O.M.A.D. (official installer; NOMAD keeps itself updated from its Command Center)"
if [[ -f "$NOMAD_DIR/compose.yml" ]]; then
  echo "  NOMAD already installed at $NOMAD_DIR, leaving it as is."
else
  run curl -fsSL "$NOMAD_INSTALLER" -o /tmp/install_nomad.sh
  run bash /tmp/install_nomad.sh
fi

say "2/6 System packages"
run apt-get update
run apt-get install -y git curl rsync qrencode avahi-daemon network-manager tlp
run systemctl enable --now tlp   # longer battery life

say "3/6 Bugout Brain files in $BOB_DIR"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$SRC/manifest/components.json" ]]; then
  run mkdir -p "$BOB_DIR"
  run cp -R "$SRC/." "$BOB_DIR/"
else
  TAG=$(curl -fsSL "https://api.github.com/repos/$REPO/releases/latest" | sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -1)
  TAG="${TAG:-main}"
  run rm -rf "$BOB_DIR"
  run git clone --depth 1 --branch "$TAG" "https://github.com/$REPO.git" "$BOB_DIR"
fi
run mkdir -p "$CONF_DIR" "$DATA_DIR"
if [[ $DRY -eq 0 ]]; then
  echo "$PROFILES" > "$CONF_DIR/profiles"
  git -C "$BOB_DIR" describe --tags --always 2>/dev/null > "$CONF_DIR/VERSION" || cat "$BOB_DIR/VERSION" > "$CONF_DIR/VERSION"
fi

say "4/6 Add-ons: $PROFILES"
PROFILE_ARGS=()
for p in $PROFILES; do PROFILE_ARGS+=(--profile "$p"); done
run docker compose -f "$BOB_DIR/addons/compose.yaml" --env-file "$BOB_DIR/addons/versions.env" "${PROFILE_ARGS[@]}" up -d
if [[ " $PROFILES " == *" core "* ]]; then run bash "$BOB_DIR/scripts/setup-ntfy.sh"; fi

say "5/6 Update checker (daily, only does anything when online, never installs without asking)"
run install -m 0755 "$BOB_DIR/scripts/bob-update" /usr/local/bin/bob-update
if [[ $DRY -eq 0 ]]; then
  cat > /etc/systemd/system/bob-update-check.service <<UNIT
[Unit]
Description=Check for a new Bugout Brain release
After=network-online.target
[Service]
Type=oneshot
ExecStart=/usr/local/bin/bob-update --check
SuccessExitStatus=0 10
UNIT
  cat > /etc/systemd/system/bob-update-check.timer <<UNIT
[Unit]
Description=Daily Bugout Brain update check
[Timer]
OnBootSec=10min
OnUnitActiveSec=1d
Persistent=true
[Install]
WantedBy=timers.target
UNIT
  systemctl daemon-reload
fi
run systemctl enable --now bob-update-check.timer

say "6/6 Kit mode"
if [[ $KIT -eq 1 ]]; then
  run hostnamectl set-hostname brain
  run bash "$BOB_DIR/hotspot/setup-hotspot.sh"
else
  echo "  Skipped (DIY install keeps your hostname and Wi-Fi). Run hotspot/setup-hotspot.sh any time."
fi

say "Done. NOMAD: http://localhost:8080  ·  Add-ons: see README for ports  ·  Updates: sudo bob-update"
