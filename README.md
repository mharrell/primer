# Primer

Read the Japanese records in English.

> **Use a throwaway account.** Primer changes what the game server sends to the app, which breaks
> the game's terms of service. Assume any account used with Primer can be banned. Primer never
> changes battle data or anything the app sends back, but that is no guarantee.

Primer is a translating proxy for the Japanese *FINAL FANTASY Record Keeper* app. The official
app runs unmodified in an Android emulator; its traffic passes through Primer, which replaces
the Japanese text in what the server sends (names, descriptions, menus, news, tutorials, and
Dr. Mog's illustrated tutorial cards) with English. Nothing the app sends back is changed.

Translations ship as **volumes**, after FF X's Al Bhed Primers: each volume teaches the game a
little more English.

## Quick start

You need Windows, [MuMu Player](https://www.mumuplayer.com/) with root turned on and the Japanese
FFRK app installed, and [Python 3.11+](https://www.python.org/downloads/) ("Add python.exe to PATH").

1. `git clone https://github.com/mharrell/primer.git` (or **Code > Download ZIP** and unzip)
2. Double-click **`Install.bat`** (once)
3. Start MuMu, then double-click **`Start Primer.bat`** and launch the game (every time)

Reached a screen that's still Japanese? Double-click **`Share new text.bat`** to send its text in
for translation ([how](docs/SETUP.md#sending-back-new-text)).

Full guide and troubleshooting: **[docs/SETUP.md](docs/SETUP.md)**. What's translated, area by area:
**[docs/STATUS.md](docs/STATUS.md)**.

## Status

An early preview ([CHANGELOG.md](CHANGELOG.md); the version is in [VERSION](VERSION)). Nearly all
of the game text the server sends comes out in English, using the Global app's names wherever they
exist, and battle text is shown in English without changing battle data. Remaining gaps are listed in
[docs/SETUP.md](docs/SETUP.md#whats-translated).

## License

Primer's code and English translations are under the [MIT License](LICENSE). FINAL FANTASY
Record Keeper and its text, names and art belong to their owners; Primer is an unofficial fan
project, not affiliated with SQUARE ENIX or DeNA.

## What's in here

| | |
|---|---|
| `proxy/primer.py` | the mitmproxy add-on |
| `volumes/` | the translations (JSON), loaded by the add-on |
| `cards/` | specs and builder for the English tutorial cards (game art is downloaded and redrawn locally, never stored here) |
| `*.bat`, `tools/` | install, start, update and emulator setup scripts |
| `docs/` | setup guide, plan, feasibility notes |

## Ground rules

See [RULES.md](RULES.md). In short: no game files, captures, account data or personal details
in this repository, ever.
