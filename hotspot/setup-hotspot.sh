#!/usr/bin/env bash
# Turn the laptop into a private Wi-Fi network so phones and tablets can use Bugout Brain with no internet.
# Makes a unique network name + random password per kit, and a printable card with two QR codes:
#   QR 1 joins the Wi-Fi, QR 2 opens Bugout Brain in the phone's browser.
#
#   sudo bash hotspot/setup-hotspot.sh            # WPA2 (works with every phone)
#   sudo bash hotspot/setup-hotspot.sh --wpa3     # WPA3 only (newer phones; stronger)
#   sudo bash hotspot/setup-hotspot.sh --new      # new password (old QR cards stop working)
#   bash hotspot/setup-hotspot.sh --card-only DIR # just render the card from an existing kit.env (testing)
set -euo pipefail
CONF_DIR="${CONF_DIR:-/etc/bugout-brain}"
KIT_ENV="$CONF_DIR/kit.env"
GATEWAY="10.42.0.1"   # NetworkManager's address for a shared (hotspot) connection
WPA3=0; NEW=0; CARD_ONLY=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --wpa3) WPA3=1 ;;
    --new) NEW=1 ;;
    --card-only) CARD_ONLY="$2"; shift ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

# 22 characters from a 31-letter alphabet with no look-alikes (0/O, 1/l/I) ≈ 109 bits: not guessable.
gen_pass() { LC_ALL=C tr -dc 'ABCDEFGHJKMNPQRSTUVWXYZ23456789' </dev/urandom | head -c 22 | sed 's/.\{4\}/&-/g; s/-$//'; }

make_card() {
  local out="$1"; mkdir -p "$out"
  # shellcheck disable=SC1090
  source "$KIT_ENV"
  local sec="WPA"   # the Wi-Fi QR standard uses "WPA" for WPA2 and WPA3
  qrencode -t SVG -m 1 -o "$out/wifi-qr.svg" "WIFI:T:${sec};S:${SSID};P:${PASS};;"
  qrencode -t SVG -m 1 -o "$out/open-qr.svg" "http://${GATEWAY}:8080/"
  cat > "$out/kit-card.html" <<HTML
<!doctype html><meta charset="utf-8"><title>Bugout Brain kit card ${KIT_ID}</title>
<style>body{font:16px/1.4 Arial,sans-serif;margin:24px;color:#161911}
.card{border:2px solid #161911;border-radius:10px;padding:20px;max-width:640px}
.row{display:flex;gap:24px}.row div{flex:1;text-align:center}img{width:200px;height:200px}
code{font-size:18px;letter-spacing:1px}small{color:#555}</style>
<div class="card"><h2>Bugout Brain · Kit ${KIT_ID}</h2>
<div class="row"><div><img src="wifi-qr.svg" alt="Join Wi-Fi"><p><b>1. Scan to join the Wi-Fi</b></p></div>
<div><img src="open-qr.svg" alt="Open Bugout Brain"><p><b>2. Scan to open Bugout Brain</b></p></div></div>
<p>Network: <code>${SSID}</code><br>Password: <code>${PASS}</code><br>Address: <code>http://${GATEWAY}:8080</code></p>
<small>Keep this card private, like a house key. Anyone with this password can join your Bugout Brain's Wi-Fi.
New password any time: <code>sudo bash /opt/bugout-brain/hotspot/setup-hotspot.sh --new</code></small></div>
HTML
  echo "Kit card: $out/kit-card.html (print it, or open it on screen and scan)"
}

if [[ -n "$CARD_ONLY" ]]; then make_card "$CARD_ONLY"; exit 0; fi
[[ $EUID -eq 0 ]] || { echo "Run with sudo." >&2; exit 1; }
command -v nmcli >/dev/null || { echo "NetworkManager (nmcli) is required." >&2; exit 1; }

mkdir -p "$CONF_DIR"; chmod 700 "$CONF_DIR"
if [[ ! -f "$KIT_ENV" || $NEW -eq 1 ]]; then
  KIT_ID="${KIT_ID:-$(LC_ALL=C tr -dc 'A-Z2-9' </dev/urandom | head -c 4)}"
  [[ -f "$KIT_ENV" ]] && KIT_ID=$(sed -n 's/^KIT_ID=//p' "$KIT_ENV")
  printf 'KIT_ID=%s\nSSID=BugoutBrain-%s\nPASS=%s\n' "$KIT_ID" "$KIT_ID" "$(gen_pass)" > "$KIT_ENV"
  chmod 600 "$KIT_ENV"
fi
# shellcheck disable=SC1090
source "$KIT_ENV"

IFACE=$(nmcli -t -f DEVICE,TYPE device | awk -F: '$2=="wifi"{print $1; exit}')
[[ -n "$IFACE" ]] || { echo "No Wi-Fi card found." >&2; exit 1; }

nmcli connection delete bugout-hotspot >/dev/null 2>&1 || true
# Intel AX201 (Latitude 5320) can only host on 2.4 GHz under Linux; band bg works on every phone.
nmcli connection add type wifi ifname "$IFACE" con-name bugout-hotspot autoconnect yes ssid "$SSID" \
  802-11-wireless.mode ap 802-11-wireless.band bg ipv4.method shared ipv6.method disabled \
  connection.autoconnect-priority 100 >/dev/null
if [[ $WPA3 -eq 1 ]]; then
  nmcli connection modify bugout-hotspot 802-11-wireless-security.key-mgmt sae \
    802-11-wireless-security.psk "$PASS" 802-11-wireless-security.pmf required
else
  nmcli connection modify bugout-hotspot 802-11-wireless-security.key-mgmt wpa-psk \
    802-11-wireless-security.proto rsn 802-11-wireless-security.pairwise ccmp \
    802-11-wireless-security.group ccmp 802-11-wireless-security.psk "$PASS"
fi
nmcli connection up bugout-hotspot
make_card "$CONF_DIR/card"
echo "Hotspot up: $SSID on $IFACE. Phones that join reach Bugout Brain at http://$GATEWAY:8080"
