# Roadmap

## Now (v0.1)
- [x] Installer: NOMAD + add-ons, dry-run mode
- [x] Add-ons: ntfy alerts, PairDrop, Paperless-ngx, Grocy, Speaches voice, OpenWebRX+, Reticulum MeshChat
- [x] Private hotspot + per-kit QR card
- [x] Pinned versions, weekly upstream watcher, opt-in updater
- [ ] First hardware test on a Latitude 5320: speed, Wh per answer, runtime on the 74 Wh battery

## Next
1. **AI librarian** (v0 in [`librarian/`](librarian/): catalog, cited Kiwix search, 55-question eval). The assistant knows what's on the box and where. A build step writes a catalog of every library, map, manual and document; the AI gets it as context and a search tool over Kiwix full-text search + Paperless + NOMAD's knowledge base, and must quote and link its sources. Indexes are built once on a fast machine and shipped prebuilt. Judged by a fixed test set of ~200 real survival questions with known answer pages: we track how often the right page is found and cited.
2. **Onboarding page.** QR 2 opens a phone-friendly start page: what's here, how to ask the AI, how to get alerts.
3. **Weather alerts from NOAA Weather Radio.** RTL-SDR → multimon-ng/sameold decodes the alert codes broadcast by NOAA transmitters (no internet involved) → ntfy pushes to every phone on the kit's Wi-Fi. Android keeps alerts coming in the background; on iPhone, alerts show while the page or app is open (Apple's background push needs the internet).
4. **Plant, tree and mushroom ID.** BioCLIP 2 (MIT) runs offline: take a photo, get the top 5 matches with the library page for each and their look-alikes. It never says anything is safe to eat.
5. **Push-to-talk voice** in the chat page.
6. **Offline routing**: BRouter (US lower 48 = 1.9 GB) + terrain and contour lines + USB GPS.
7. **Radio extras**: Pat (Winlink email over ham radio, licensed operators), CHIRP radio programming, public-domain frequency references.
8. **Kit imaging**: build one golden image and clone it to every kit; per-kit Wi-Fi password and card made on first boot.
