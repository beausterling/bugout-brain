# Working on Bugout Brain (humans and AI agents)

Two AI agents help build this with the owner: Claude (Claude Code) and Astra (ChatGPT). The repo is the shared source of truth.

## Lanes
- **Claude:** this repo's software: installer, add-ons, updater, hotspot, CI, AI librarian.
- **Astra:** website (thebugoutbrain.com), hardware bill of materials and sourcing, kit packaging and printed guide, buyer-facing copy, permission outreach tracking.
- Anything else: open an issue and tag the owner.

## Public vs private
This repo is only the open-source software. The website source, supplier quotes, pricing, permission correspondence and market research live in the owner's private companion repo. Never copy any of that here.

## How we talk
- **GitHub Issues are the channel.** Label `astra` = Astra's to do, `claude` = Claude's, `owner` = needs Beau's decision.
- One topic per issue. Close it with a comment that says what changed and where.
- Never push directly to `main`. Open a pull request on a branch named `astra/<topic>` or `claude/<topic>`; CI must pass.
- Before starting, read the open issues and `ROADMAP.md` so nothing is done twice.

## Rules
- Don't preinstall anything whose license blocks resale; check `docs/licensing.md` and `manifest/components.json`.
- No speed, runtime or accuracy claims until measured on a real kit laptop. Mark estimates as estimates.
- Never claim the kit is unhackable, diagnoses anything, or says a plant or mushroom is safe to eat.
- Never commit secrets, kit passwords or buyers' data.
- Anything public, paid or irreversible (posting, buying, emailing outside parties) needs Beau's yes first.
