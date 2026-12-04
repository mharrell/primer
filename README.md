# Primer

Read the Japanese records in English.

Primer is a translating proxy for the Japanese *FINAL FANTASY Record Keeper* app. The official
app runs unmodified in an Android emulator; its traffic passes through Primer, which replaces
the Japanese text in what the server sends (names, descriptions, menus, news, tutorials, and
Dr. Mog's illustrated tutorial cards) with English. Nothing the app sends back is changed.

Translations ship as **volumes**, after FF X's Al Bhed Primers: each volume teaches the game a
little more English.

**Setup: [docs/SETUP.md](docs/SETUP.md).** Use a throwaway account: see the warning there.

## Status

An early preview ([CHANGELOG.md](CHANGELOG.md); the version is in [VERSION](VERSION)). Nearly all
of the game text the server sends comes out in English, using the Global app's names wherever they
exist, and battle text is shown in English without changing battle data. Remaining gaps are listed in
[docs/SETUP.md](docs/SETUP.md#whats-translated).

## What's in here

| | |
|---|---|
| `proxy/primer.py` | the mitmproxy add-on |
| `volumes/` | the translations (JSON), loaded by the add-on |
| `cards/` | specs and builder for the English tutorial cards (game art is downloaded and redrawn locally, never stored here) |
| `tools/` | emulator setup (certificate + proxy) |
| `docs/` | setup guide, plan, feasibility notes |

## Ground rules

See [RULES.md](RULES.md). In short: no game files, captures, account data or personal details
in this repository, ever.
