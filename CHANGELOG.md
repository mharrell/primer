# Changelog

## 0.1.1 (2026-12-03)

- Card builder: shows progress, stops with one clear message when the image server can't be
  reached, and sums up missing originals instead of listing every card.

## 0.1.0 — first tester preview (2026-12-03)

First version shared outside the workspace. Private: for invited testers only.

- **Proxy** (`proxy/primer.py`): translates what the server sends (JSON, help pages, the app's
  page script) into English; nothing the app sends is changed. Formats dates as M/D/YYYY,
  shrinks labels that would overflow, and uses the account's in-game name where the story
  addresses the player character.
- **Volumes**: about 34,000 phrases, 11,000 effect clauses, menus, help pages, missions, news,
  Relic Draw banners and Dr. Mog's tutorial dialogue. Global app names wherever they exist.
- **Tutorial cards**: specs for all 116 of Dr. Mog's illustrated cards; `cards/build_cards.py`
  downloads the originals and redraws them in English on your machine.
- **Setup**: `tools/setup_emulator.ps1` installs the certificate and proxy in MuMu Player;
  `docs/SETUP.md` walks through everything.
- **Update notice**: a git clone checks for newer translations when `mitmdump` starts (notify
  only, never updates by itself).

Known gaps: story scenes, many event texts, and most text inside pictures are still Japanese;
about half of soul break and ability effect descriptions are fully English.
