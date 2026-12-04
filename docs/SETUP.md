# Setting up Primer

Primer sits between the Japanese FFRK app and the game's server. The app runs unmodified in an
Android emulator on your PC; its traffic goes through **mitmproxy** on the same PC, and Primer
(a mitmproxy add-on) rewrites the Japanese text the server sends into English before the app
sees it. Nothing the app sends back to the server is changed.

## Read this first

- **Use a throwaway account.** Changing what the server sends breaks the game's terms of
  service. Nothing here touches your requests, but assume any account used with Primer could
  be banned. Don't use an account you care about.
- **It's a work in progress.** About three quarters of the game's text comes out in English.
  Some screens are still Japanese (and anything drawn into pictures, apart from Dr. Mog's
  tutorial cards, stays Japanese). See "What's translated" below.
- **Windows only, as written.** The steps use MuMu Player and PowerShell. Other emulators work
  in principle if they allow root and a system CA certificate; the steps would differ.

## What you need

| | |
|---|---|
| PC | Windows 10 or 11 |
| Emulator | [MuMu Player](https://www.mumuplayer.com/) (tested with its Android 15 image) |
| Game | The Japanese *FINAL FANTASY Record Keeper* app installed in the emulator (package `jp.mbga.a12019103.lite`) |
| Python | 3.11 or newer, from [python.org](https://www.python.org/downloads/) ("Add python.exe to PATH" ticked) |
| Git (recommended) | [Git for Windows](https://git-scm.com/download/win), so you get update notices and can `git pull` |

## 1. Install Primer

```powershell
git clone https://github.com/mharrell/primer.git
cd primer
```

No GitHub account is needed. (If you downloaded a zip instead, unzip it and open the folder; you
won't get update notices.)

In **PowerShell**, in the Primer folder:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## 2. Start the proxy once

```powershell
.venv\Scripts\mitmdump -p 8080 -s proxy\primer.py
```

The first run creates mitmproxy's certificate in `%USERPROFILE%\.mitmproxy`. If Windows Firewall
asks, allow access on private networks. You should see lines like:

```
[primer] volumes: dungeon 457, effect 11357, phrase 33954, ...
[primer] Primer 0.1.3
[primer] tutorial cards not built yet (optional): run cards/build_cards.py
[primer] translations are up to date
```

Leave it running; it's what does the translating.

## 3. Prepare the emulator

1. In MuMu Player, open the instance's **Settings → Other** (wording varies by version) and turn
   **Root permission** on, then restart the instance.
2. Find the instance's **adb port**: MuMu's multi-instance manager shows it; the first instance
   is normally `16384`.
3. In a second PowerShell window in the Primer folder:

```powershell
powershell -ExecutionPolicy Bypass -File tools\setup_emulator.ps1 -Port 16384
```

This installs mitmproxy's certificate inside the emulator, points the emulator's proxy at your
PC (`10.0.2.2:8080`) and closes the game so its next launch picks everything up.

## 4. Build Dr. Mog's tutorial cards (optional)

Each feature tutorial comes with an illustrated card. Primer doesn't ship game art, so this
step downloads the original cards from the game's public image server and redraws them in
English on your machine (about 120 images, a minute or two):

```powershell
.venv\Scripts\python cards\build_cards.py
```

The results go to `local\images\`, which the proxy picks up automatically (restart `mitmdump`
if it was already running).

**Also optional: effect summaries.** Primer translates ability, soul break and relic descriptions
itself. If you'd rather see the FFRK Community Database's short summaries with numbers ("BLK,
Fire: One single attack (1.50)"), download that spreadsheet as `.xlsx` and run:

```powershell
.venv\Scripts\python tools\build_effects.py "C:\path\to\FFRK Community Database.xlsx"
```

They're the community's work, so they aren't included here; this builds them on your machine.

## 5. Play

With `mitmdump` running (step 2), launch the game in the emulator. Primer also picks up your
in-game name and uses it where the story addresses your character; it's kept only in
`%USERPROFILE%\.mitmproxy\primer_player.txt`.

## Every time you restart MuMu

The certificate install doesn't survive an emulator restart. Before launching the game:

```powershell
powershell -ExecutionPolicy Bypass -File tools\setup_emulator.ps1 -Port 16384
```

## Updating

New translations arrive as commits to the Primer repository. If you installed Primer with
`git clone`, the proxy checks for them each time `mitmdump` starts and prints a line such as
`[primer] 3 updates available ... run 'git pull'`. It never updates by itself. To update:

```powershell
git pull
```

then restart `mitmdump`, and rerun `.venv\Scripts\python cards\build_cards.py` if the message
mentions cards. (If you unzipped Primer instead of cloning, there's no automatic check: grab
a fresh copy.) To turn the check off, add `--set primer_update_check=false` to the `mitmdump`
command.

## Going back to normal

The emulator only has internet while `mitmdump` is running. To use it without Primer:

```powershell
powershell -ExecutionPolicy Bypass -File tools\setup_emulator.ps1 -Port 16384 -Off
```

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| "Can't connect", endless loading | MuMu was restarted, so the certificate is gone | rerun `setup_emulator.ps1`, then relaunch the game |
| No internet at all in the emulator | `mitmdump` isn't running | start it (step 2), or turn the proxy off (`-Off`) |
| `no root on 127.0.0.1:...` | root is off for that instance | enable root, restart the instance, rerun |
| `adb not found` | MuMu installed somewhere unusual | add `-Adb "C:\path\to\adb.exe"` |
| Buttons, tabs or menus still Japanese | those texts are drawn by the app's page script | fully close and relaunch the game |
| Some text still Japanese | not translated yet | that's expected for now; see below |

## What's translated

- Most menus, buttons, tabs and help pages
- Hero, ability, soul break, relic and item names (Global app names where they exist)
- Missions, news posts, Relic Draw banners and their details
- About half of soul break / ability effect descriptions (they're translated clause by clause)
- Dr. Mog's feature tutorials (dialogue) and their illustrated cards (once built, step 4)

Not yet: story scenes, many event-specific texts, most text inside pictures.

## Feedback

Anything that looks wrong, reads oddly, overflows its box or is still Japanese where you'd
expect English: a screenshot plus where you were in the game is perfect. Mention the version
from the `[primer] Primer x.y.z` line. What changed between versions is in
[CHANGELOG.md](../CHANGELOG.md).
