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
3. Our own translations for JP-only content, kept consistent through `docs/GLOSSARY.md`.

## Phases

0. **Feasibility check** (emulator test account only). Answer before building anything:
   - Does the client verify downloaded files against the hashes the server sends? If so, rewritten layouts and images are rejected or re-downloaded.
   - Does any request send back data derived from a response (checksums, echoed strings, signatures over received content)?
   - Does the app run normally with a changed UI string table, changed API text, and Latin text in its fonts?
1. **API text**: one addon rewriting names and descriptions in API responses from a first volume.
2. **Interface strings and layout text.**
3. **Images**, most-seen first, once RULES 1 has a decision.
4. **Story and event text**, with the glossary.
5. **Packaging**: a desktop tool that runs the proxy and does the one-time emulator setup. Distribution is a separate decision.

## Volumes and what they contain

Volumes are currently keyed by the Japanese text they replace, which means they contain game text. Before anything is shared, re-key them by stable ids (interface string ids such as `sortmodal_main_atk`, entity ids for names) so a volume holds only our English. Until then the volumes and their working files stay outside this repository.

## Open questions

- Has anyone archived the Global client's interface strings or story text?
- How do players without a rooted emulator trust the proxy's certificate?
