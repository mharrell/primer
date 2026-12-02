# Rules

Primer may one day be shared with other players, so it is built clean from the first commit.

1. **No game files.** No art, sounds, scripts, layouts, fonts or data dumps from the game, in any form, including "just for testing". Translated images are derived from game art: they are kept out of this repository until there is an explicit decision on how they are produced and shipped.
2. **No captures.** Proxy captures, saved responses and HTML shells contain session tokens and account ids. They stay in the sibling research workspace (`radical librarians`, gitignored there) and never come here.
3. **No account or personal data.** No account ids, player names, device ids, emails, real names, local paths that name a person, or screenshots of an account.
4. **Code and translations only.** This repository holds the proxy code, the translation volumes (our own English text keyed by ids), the glossary, and documentation.
5. **Official Global text is used by reference, sparingly.** Short official names (characters, abilities, items, places) keep players' existing vocabulary. Longer official text (story, descriptions) is not copied wholesale; a decision on that comes before any release.
6. **Test on a throwaway account.** Never on a main account. Rewriting what the server sends breaks the game's terms of service: assume any account used with Primer can be banned.
7. **Nothing is pushed or published without an explicit decision.** The repository has no remote until then. Before a first push, check the author identity on every commit.
