# Feasibility check

Findings from reading the client code (from the research workspace; no code is copied here) and from test runs on the emulator test account.

## 1. Downloaded files and their hashes: solvable

- Every file the client downloads is declared with a `hash`, which is the base64 MD5 of the file's content (45 of 45 files checked).
- The client's own script uses the hash as a cache key: a changed hash means "download again". Whether the native downloader also verifies content against it is not yet tested.
- **Consequence:** when Primer rewrites a layout or an image, it must also rewrite that file's declared hash to the MD5 of the new content, everywhere it is declared (battle payloads, asset lists). Those declarations arrive in server responses, which Primer already handles.

## 2. Data the client sends back: numbers only

- A battle payload carries an obfuscated **server snapshot** (JSON, every character shifted by one), and the client computes its own **client snapshot** from the payload it received. Both travel back inside the encrypted battle result, so the server can compare them.
- Both snapshots contain **only numbers**: HP, ATK/DEF/MAG/RES/MND/SPD/ACC/EVA/critical, soul break gauges, ability use counts, a few related values. No names, descriptions or other text.
- **Consequence:** Primer must never change a number in a battle payload. Renaming things is outside these checks.

## 3. The signed message channel: not touched

- The client has one channel that signs and compresses its messages (a keyed hash over each message; a mismatch drops the message). It is the real-time publish/subscribe socket used for multiplayer, not the normal API.
- **Consequence:** Primer leaves it alone.

## 4. Still to test on the emulator

- Does the app run normally when API text is replaced? (First live test: dungeon names.)
- Does the native downloader accept a rewritten file whose declared hash was updated?
- Do the fonts draw every Latin character the translations need?
