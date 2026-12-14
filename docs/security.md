# Security: what Bugout Brain protects, and what it can't

## What we do
- **Nothing leaves the box.** No accounts, no cloud, no telemetry. NOMAD has none either.
- **Private Wi-Fi per kit.** `hotspot/setup-hotspot.sh` makes a unique network name and a 22-character random password (about 109 bits). Guessing it is not practical for anyone, including well-funded attackers. WPA3-only mode (`--wpa3`) adds protection against offline password guessing for phones that support it.
- **QR card.** The password is printed only on the kit card. Treat it like a house key. `--new` makes a new password and the old card stops working.
- **Alerts can't be spoofed from the Wi-Fi.** Phones can only *read* alerts; only the box holds the token that can *send* them (`scripts/setup-ntfy.sh`, checked in CI).
- **Tested updates only**, and only when you say yes.
- **Battery:** TLP power management.

## Planned
- Full-disk encryption (LUKS) on kits, so a stolen laptop is a brick without the passphrase.
- Firewall: Bugout Brain apps answer only on the kit's own Wi-Fi.
- HTTPS on the local network, and logins on every app.
- A "radio silence" switch that turns off Wi-Fi and Bluetooth in one tap.

## What no product can promise
- **"Unhackable" doesn't exist.** A government with physical access to the laptop, an unpatched bug, or the password card can get in. We reduce the attack surface; we don't claim zero.
- **Radio can be detected.** Any Wi-Fi, LoRa or ham transmission can be noticed and located with direction-finding gear. Encryption hides *what* you say, not *that* you're transmitting. If staying hidden matters, use radio silence.
- **Physical access wins** without disk encryption.
- **The people on your Wi-Fi are trusted.** Anyone with the password can use the apps.

## Is this like Tailscale?
No. Tailscale connects your devices to each other *over the internet*, and it needs Tailscale's servers to set up connections. Bugout Brain's hotspot is a local radio network the laptop broadcasts itself: it works with no internet at all, within roughly Wi-Fi range (about 30–50 m indoors). Tailscale could be an optional extra later for reaching your box from far away *while the internet is up*.
