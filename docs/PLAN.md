# Plan

## Design

The official app, unmodified, in a PC emulator. Its HTTPS traffic goes through a local mitmproxy instance with the Primer addon, which rewrites **responses only**:

| Layer | Where the text lives | How Primer changes it |
|---|---|---|
| API data | JSON responses (names, descriptions, messages) | replace by id from a volume |
| Interface strings | the UI string table the client loads | replace by string id |
| Layout text | text nodes inside layout files the client downloads | replace by layout path + node |
| Text in images | banners, titles, buttons drawn as pictures | serve an English image (later; see RULES 1) |
| App shell | the few native screens (startup, download, errors) | left in Japanese |

Requests are never modified, so the server receives exactly what an unmodified client sends.

## Where the English comes from

1. Official Global names (characters, abilities, soul breaks, gear, places, enemies).
2. In-game official English, where the JP client has any.
3. Our own translations for JP-only content, kept consistent through a glossary of settled terms (Global terms win).

## Phases

0. **Feasibility check**: done ([FEASIBILITY.md](FEASIBILITY.md)). Response rewriting works; the app's native file cache is outside the proxy, so interface text is changed in the page script instead.
1. **API text**: done (names, descriptions, effects, missions, news, banners).
2. **Interface strings and layout text**: mostly done, through the page script.
3. **Images**: Dr. Mog's tutorial cards done, built locally from specs (RULES 1). Other pictures not started.
4. **Story and event text**, with the glossary: next.
5. **Packaging**: 0.1.0 is a git repository plus a setup guide and an emulator script, for invited testers. A one-click desktop tool and any wider distribution are separate decisions.

## Volumes and what they contain

Volumes are currently keyed by the Japanese text they replace, which means they contain game text. The repository is public since 2026-12-04 with them as they are; re-keying them by stable ids (interface string ids such as `sortmodal_main_atk`, entity ids for names) so a volume holds only our English (RULES 4) is an open item.

## Open questions

- Has anyone archived the Global client's interface strings or story text?
- How do players without a rooted emulator trust the proxy's certificate?
