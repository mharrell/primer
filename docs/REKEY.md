# Re-keying the volumes

**Goal (RULES 4):** a volume holds only our English, not the game's Japanese text. Today most volumes
are keyed by the exact Japanese they replace, so the public repository carries about 1.4 million
characters of game text in its keys.

## Where the Japanese is (2026-12-04)

| kind | entries | Japanese in keys (chars) | notes |
|---|---:|---:|---|
| phrase | 45,468 | 1,156,106 | API text: names, descriptions, news, help, tips |
| dom | 2,510 | 116,932 | page text swapped in the browser |
| template | 3,226 | 49,529 | page-template text nodes |
| pattern | 643 | 21,605 | regex fragments ("の転移水晶", "を撃破") |
| ui_id | 496 | 19,781 | already keyed by interface id; the Japanese is a fallback |
| ui | 1,235 | 17,708 | interface strings by text |
| dungeon | 457 | 2,751 | dungeon names |

(`effect` is no longer in the repository: each user builds it locally.) About 1,900 values also
contain Japanese on purpose (kept hashtags, names left as they are); those are reviewed in stage 3.

## Approach: hash keys, ids where the game has them

1. **Hashed keys (stage 1, covers phrase/dom/template/ui/dungeon).** Key each entry by a hash of
   the normalized Japanese (trimmed; `{player}` and `{n}` placeholders as today), e.g. the first
   16 hex digits of SHA-256. The proxy hashes the text it sees and looks that up, so matching
   works exactly as now, and the volume stores no game text. The page script needs the same hash
   in JavaScript (a small synchronous implementation; the proxy can also precompute a lookup for
   the page's own text). Cost: the volumes stop being readable by people, so translators work from
   the local work files (`.tmp/primer_work`, Japanese included, never committed), and lint and the
   regression check run on those.
2. **Ids where they exist (stage 2, optional).** Interface strings (`ui_id`) and entity names (items,
   abilities, soul breaks, characters) have stable game ids; keying by id survives the game
   changing a string's wording. Worth doing for names; hashing stays the fallback.
3. **Patterns and leftovers (stage 3).** Patterns keep short Japanese fragments (particles,
   grammar). They are structural and not game prose, but review them: replace the long ones
   (whole sentences with slots) by hashed templates where possible. Review the values that
   contain Japanese.

## Order of work

1. Add hashed lookup to the proxy alongside the current lookup (both work), with tests: every
   captured string must translate identically either way (`tools/primer/check.py`).
2. Build the hashed volumes from the work files; ship them next to the old ones for one release.
3. Switch the page script; drop the Japanese-keyed volumes; ship.
4. Stage 2 and 3 as follow-ups.

## Not covered by re-keying

Git history keeps the old Japanese-keyed volumes (and, until removed, the community effect lines).
Removing them from history means rewriting it and force-pushing, which breaks existing clones;
that is a separate decision for the owner.
