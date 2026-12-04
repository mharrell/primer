# Rules

Primer may one day be shared with other players, so it is built clean from the first commit.

1. **No game files.** No art, sounds, scripts, layouts, fonts or data dumps from the game, in any form, including "just for testing". Translated images are derived from game art, so they are never stored here either: the repository holds only a spec per image (where the Japanese sits, what English goes there), and `cards/build_cards.py` downloads the originals and renders the English versions on the user's own machine, into the gitignored `local/`.
2. **No captures.** Proxy captures, saved responses and HTML shells contain session tokens and account ids. They stay in the sibling research workspace (`radical librarians`, gitignored there) and never come here.
3. **No account or personal data.** No account ids, player names, device ids, emails, real names, local paths that name a person, or screenshots of an account.
4. **Code and translations only.** This repository holds the proxy code, the translation volumes (our own English text keyed by ids), the glossary, and documentation.
5. **Official Global text: names only.** Short official names (characters, abilities, items, places) keep players' existing vocabulary. Longer text (story, descriptions, help) is our own translation, never copied from Global (decided 2026-12-04). The same goes for community-written text: it isn't stored here; users can build it locally (`tools/build_effects.py`).
6. **Test on a throwaway account.** Never on a main account. Rewriting what the server sends breaks the game's terms of service: assume any account used with Primer can be banned.
7. **Nothing is published without an explicit decision.** The owner made the repository public on 2026-12-04. Everything pushed here is public from then on: run the checks (lint, regression, safety) before every push, and check the author identity on every commit. Publishing anywhere else (releases, packages, forums) is still a separate decision.
