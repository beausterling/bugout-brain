# Bugout Brain

**An offline emergency computer.** Maps, medical and repair libraries, a local AI assistant, radio tools and a private Wi-Fi network for your group, all working with no internet.

Bugout Brain is built on [Project N.O.M.A.D.](https://github.com/Crosstalk-Solutions/project-nomad) (Apache-2.0) and adds the pieces a household or group needs when the grid and the internet are down. It is free and open source. Use it two ways:

1. **Install it on your own hardware** with the script below.
2. **Join the free interest list** at [bugoutbrain.co](https://bugoutbrain.co): a rugged case with a laptop, battery and folding solar panel, everything preinstalled and tested.

> Status: early development (v0.1). The installer and add-ons are tested in CI on Ubuntu; full hardware testing on the kit laptop is next. Expect changes.

## Install (Debian or Ubuntu, 16 GB RAM recommended)

```bash
curl -fsSL https://raw.githubusercontent.com/beausterling/bugout-brain/main/install.sh -o install.sh
less install.sh          # read it first, it runs as root
sudo bash install.sh     # NOMAD + core add-ons
```

Choose add-ons with profiles: `sudo BOB_PROFILES="core records voice radio mesh" bash install.sh`

## What you get

| | What | Powered by | Port |
|---|---|---|---|
| Base | Offline Wikipedia, medical, repair and survival libraries, maps, Khan Academy, local AI chat | Project N.O.M.A.D. | 8080 |
| core | Alerts pushed to every phone on the kit's Wi-Fi | ntfy | 8101 |
| core | AirDrop-style file sharing between any phones, in the browser | PairDrop | 8102 |
| records | Document vault: scan IDs, deeds, insurance, prescriptions | Paperless-ngx | 8103 |
| records | Pantry and supplies, expiry dates, days of food left | Grocy | 8104 |
| voice | Talk to it and hear answers, fully offline | Speaches (Whisper + Piper) | 8105 |
| radio | NOAA Weather Radio, aircraft, marine bands in any browser (needs a USB RTL-SDR) | OpenWebRX+ | 8106 |
| mesh | Encrypted chat over long-range LoRa radios or Wi-Fi, no cell network | Reticulum MeshChat | 8107 |
| kit | Private Wi-Fi hotspot with a QR card: scan to join, scan to open | NetworkManager + qrencode | — |

Coming next: see [ROADMAP.md](ROADMAP.md) (AI librarian that knows every file on the box, plant/tree/mushroom ID, weather alerts from NOAA radio, offline routing).

## Updates

- **NOMAD** updates itself from its Command Center.
- **Everything Bugout Brain adds** is pinned to a tested version in [`manifest/components.json`](manifest/components.json). Every week a GitHub Action checks each upstream project for a new release, confirms its container image exists, and opens a pull request. CI tests it, and a tagged release ships it.
- **On the box**, `bob-update --check` runs daily. If you're online and a new release exists, every phone on the kit's Wi-Fi gets a notification. Nothing installs until you run `sudo bob-update` and say yes. Offline, it does nothing.

## Security and honesty

Read [docs/security.md](docs/security.md). Short version: your data stays on the box, the Wi-Fi uses a unique random password per kit, and nothing is sent anywhere. No computer is unhackable, and we say exactly where the limits are.

## Content licenses

We only preinstall content whose license allows it on hardware we sell. Some great material (Khan Academy, TED, some medical field guides) is non-commercial; the kit downloads it for you on first boot instead. See [docs/licensing.md](docs/licensing.md).

**AI and medical disclaimer:** the AI can be wrong. Verify anything important against the original source in the library. Bugout Brain does not diagnose, prescribe, or tell you a plant or mushroom is safe to eat.

## License

Apache-2.0 (same as Project NOMAD). Each bundled project keeps its own license; see `manifest/components.json`.
