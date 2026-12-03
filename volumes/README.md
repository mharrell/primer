# Volumes

Translation tables the proxy loads (`--set primer_volumes=<this folder>`). Files load in name order and
later files win, so the `x_*` volumes refine the base ones and `x_zz_extra.json` has the last word.
Every file is `{"kind": ..., "entries": ...}`:

| kind | entries | used for |
|---|---|---|
| `phrase` | Japanese string → English | any JSON string matched exactly; `<li>` items and lines of multi-line text too |
| `pattern` | `[regex, template]` list | sentence shapes (`{1}`… are captured pieces, each translated on its own) |
| `effect` | ability/soul break name → effect line | descriptions replaced by name |
| `ui`, `ui_id` | text-master key or id → English | the client's built-in UI strings |
| `template`, `dom` | page text → English | swapped in the page itself (needs an app restart to change) |
| `dungeon` | dungeon id → name | dungeon names |

`{player}` in any English text is the player character (デシ in the Japanese, Global's Tyro). The proxy
fills in the account's own name, read from `user.name` in the game's responses and cached in mitmproxy's
config folder, never here; until it has been seen, "Tyro".

**Keys are still the original Japanese text.** That is fine for this private repository; before any
public release they are to be re-keyed by id, and longer official Global text reviewed (see RULES.md 4–5).
Short official names come from the FFRK Community Database's Global names.
