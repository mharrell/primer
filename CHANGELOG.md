# Changelog

## Unreleased

- **Text that's still Japanese is noted for translation.** Some text only shows once (story scenes,
  first clears, tutorials). Primer now notes anything it couldn't translate in `local/seen/` on your PC,
  leaving out other players' names and messages and replacing your account name with `{player}`.
  **`Share new text.bat`** packages what's new for sending back (see docs/SETUP.md). To turn it off:
  `--set primer_seen=`.
- **Story scenes**: the FFVII Midgar opening (Avalanche's first meeting), the Gigas Colosseum
  arrival, the forces of Chaos opening and Namingway's Painting of Chaos (Labyrinth) scene.
- **Unowned heroes' pages**: every soul break, legend materia and ability line in English.
- Effect lines name their follow-ups and modes instead of "triggers a follow-up"; "Memory Light
  Shard" used everywhere.
- **Gigas Colosseum** rules and help, **Dreamless** dungeon pages and Bahamut's scene, the **Lich
  Paradox** Chaos fight (Curse Replicas, rank missions, custom rules), the Lich and Nightmare
  scenes, training grounds and Destiny Arena battles, more heroes' soul breaks and items.
- 絶夢 is "Dreamless" everywhere (幻夢 stays "Dreambreaker").

## 0.2.1 (2026-12-06)

- **Hero name pictures in English**: hero lists (Memory Lab, party) show names as pictures; Primer
  now draws English ones from each hero's translated name (display only).
- **Cardia**: Dreambreaker and Nightmare dungeons, Odin and Dark Odin, Historia Link, difficulty tiers.
- **Event pages**: every event's page templates in English (Chaos, Gigas, Crystal Dungeons and more),
  plus about 1,000 event intros and interface texts.
- **Soul breaks**: whole families covered for every hero (Breaking Flash/Art, Arcane Boost, job Limit
  Chains), main-account heroes' texts, "<hero> only".
- **Relic Draw stamp cards**, anniversary pages and notices, translated line by line.
- Memory Lab "Owned"/"Cost" labels, party set "Load" button, shorter sort-filter labels,
  "Historia Crystal (I)" in battle.
- `docs/STATUS.md`: what's translated, area by area.

## 0.2.0 (2026-12-04)

- **One-click setup.** `Install.bat` (once: Python environment, certificate, tutorial cards),
  `Start Primer.bat` (every time: finds the MuMu instance, sets it up, runs the proxy),
  `Update.bat` and `Turn off proxy.bat`. The emulator's adb port is found automatically.
- Setup guide rewritten around them; README quick start.
- Magicite dungeons (pages, boss tips, rewards), Dr. Mog's magicite story, Power-up Dungeon
  intros (Cloud's Battle Lessons!, Kite's Exchange, orb/fragment dungeons, Krakka Farm).
- Picture labels in menus that open later (the party Enhance menu) get their English.

## 0.1.6 (2026-12-04)

- **The repository is public**, under the MIT License (Primer's own code and translations only).
- **Effect summaries from the FFRK Community Database are no longer included.** Descriptions are
  Primer's own translation of the in-game text (it covers nearly all of them). To get the
  community's summaries with numbers, build them locally: `tools/build_effects.py` (docs/SETUP.md).
- **Party labels** show English names (Series, Element, Magicite, Favorites...), drawn over the
  label pictures only; nothing sent to the server changes.
- **Labyrinth**: dungeon pages, paintings, quick explore, chests, fatigue, exploration messages,
  boss tips and mechanics, the progress map. Global names where they exist; see the glossary.
- Never rewrites link fields (`*_url`), even when the server puts text in them.

## 0.1.5 (2026-12-04)

- **Battle messages translated in advance.** The battle page's own message table (about 120
  messages) is now in English: dungeon and world unlocks ("Mount Hobs (FFⅣ) is now open!",
  force dungeons included), "X joined the party!!", "X learned Y!", "N to next Lv", Record Board
  unlocks, continue and Mythril prompts, party wipes, battle timeouts and connection errors.

## 0.1.4 (2026-12-04)

- **English battle text.** Soul break names and details, ability names, enemy names, special-score
  objectives and the reward lines now show in English during battle. Battle data is still never
  changed: the battle page swaps text just before it's drawn, and wins come back clean (checked on
  event and story battles). A few result-screen labels (Battle Results, Gil, EXP, Next) are drawn by
  the game's own layout files and stay Japanese. To turn it off: `--set primer_battle_text=false`.
- Party labels show their pictures again (they all read "Sort label").
- Quick-battle dialog, "Changes saved." toast, shorter "with no KOs" special-score wording.

## 0.1.3 (2026-12-04)

- English no longer breaks mid-word in Notices posts ("Rec|ord Keeper"): the word-wrap rule now
  outranks the game's own styles everywhere.
- Translations: item, relic, status and ability names; ability and soul break descriptions; help
  pages, mission notes and the latest news (about 99% of captured text).

## 0.1.2 (2026-12-03)

- **Battles are no longer touched.** With battle data translated, the server marked every
  battle won through Primer as cheated (`is_cheated: 1`) and voided the result. Primer now
  leaves the battle page and every battle endpoint exactly as the server sends them, so
  in-battle names stay Japanese for now. If you played battles with 0.1.0 or 0.1.1, update.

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
