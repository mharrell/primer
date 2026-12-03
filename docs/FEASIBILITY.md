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

## 4. First live test: API text replaced, app unaffected (Dec 2)

- Primer replaced the nine dungeon names in an event's `/dff/world/dungeons` response. The unmodified app showed them in English ("Arena of Myriad Forms 1" to "9") in its normal list, laid out and sized like the originals.
- The game's font draws Latin text cleanly.
- The app kept working normally afterwards (navigation, other screens).

## 5. Phrases and the interface table (Dec 2)

- **Phrase table** (12,796 exact Japanese names -> English, applied to every string value of every API response): characters, abilities, gear, items, enemies, dungeons and role types appear in English across screens. Seen live: party list, status view, dungeon lists.
- **Interface table**: the shell page (`/dff/`, HTML) carries the client's interface string table in `<script id="text-master">`, a JSON object of 3,080 strings keyed by id. Primer rewrites it on the way in; 1,235 distinct strings (every entry up to 100 characters) are translated, which replaces 2,271 entries. The app loads and runs normally with it: nothing checks this table's integrity.
- **Not covered yet**:
  - HTML templates inside the game's scripts (`/dff/static/js/...`): dialog titles, tabs and some buttons. Static files, cache-keyed by content hash; next test.
  - Text drawn into images (home screen, menus, help cards).
  - Tutorial and story dialogue: arrives as API JSON (`/dff/user/proceed_func_tutorial`, `tutorial_talks[].content`), so it can be translated like the rest, sentence by sentence.
  - 690 long interface strings (help pages, gacha descriptions; 466,000 characters).
- **Layout lessons**: buttons are sized for 4 to 6 Japanese characters; long English labels wrap ("Elemental Attack Boost" takes three lines). Labels need short forms. In the sort dialog, "優先" reads better as a bare label than "X first".

## 6. Static files never pass through the proxy (Dec 2)

- The app's native file cache (scripts such as `templates.js` and `app.js`, layouts, art, sounds) downloads **outside the HTTP proxy**. In every capture there are zero `/dff/static/lang/ab/` requests, and the only scripts seen are two small ones the web view loads itself. With its cache entry removed, the device re-downloaded `templates.js` with nothing reaching the proxy.
- Pointing the shell at a renamed bundle stopped the game at load (system error 1014): the native cache serves only files it knows.
- **Consequence:** layouts, images and script bundles cannot be rewritten by a proxy. The asset-hash question is moot for Primer.
- **What works instead:** the shell page does pass through the proxy and runs first. Primer injects a small script into it that swaps known Japanese text nodes for English as the game's templates render them (a MutationObserver over the document). Verified live on the gear sort dialog: title, tabs, section header and button all in English, with no change to any downloaded file.
- **Still out of reach:** text drawn into images, and text the game draws on its canvas (battles, layouts).

## 7. Descriptions, dialogue and sentence patterns (Dec 2)

- **Descriptions**: any API object whose `name` is a known ability, soul break or relic gets its `description` replaced by the database's English effect line, prefixed with school and element ("BLK, Fire: One single attack (1.50)"). 11,357 lines.
- **Dialogue**: tutorial conversations arrive as API JSON (`tutorial_talks[].content`) and translate as exact phrases; `{DESI}` (the player's name) and `{n}` (line break) are kept. 43 lines so far.
- **Sentence patterns**: missions and similar text follow a few dozen shapes ("Xを3回クリアしよう"). A pattern volume of regular expressions translates them; each captured piece (a name, a number, a bracketed title, an "or" list) is translated on its own, and if any piece stays Japanese the string is left untouched. Verified live: daily missions read "Clear any dungeon 2 times".
- **Short labels by id**: an id-keyed interface volume (`ui_id`) overrides the text-keyed one; used for the sort dialog's buttons, which wrap badly when long.

## 8. Still to test

- Does the native downloader accept a rewritten file whose declared hash was updated?
- Does every screen that shows a dungeon name take it from this response, or do some use cached or other data?

## Operational notes

- The emulator trusts the proxy only through a certificate mounted at runtime; restarting the emulator removes it, and the app then reports "We're not able to connect" exactly as if offline. Reinstall the certificate after every emulator restart, then relaunch the app.
