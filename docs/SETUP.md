# Setting up Primer

Primer sits between the Japanese FFRK app and the game's server. The app runs unmodified in an
Android emulator on your PC; its traffic goes through a small proxy on the same PC, which rewrites
the Japanese text the server sends into English before the app sees it. Nothing the app sends back
to the server is changed, and battle data is never touched.

## Read this first

- **Use a throwaway account.** Changing what the server sends breaks the game's terms of
  service. Assume any account used with Primer could be banned. Don't use an account you care about.
- **It's a work in progress.** Nearly all menus, names, descriptions, help, news, events and
  battle text come out in English; text drawn into pictures mostly stays Japanese. See "What's
  translated" below.
- **Windows and MuMu Player, as written.** Other emulators work in principle if they allow root;
  the steps would differ.

## What you need

| | |
|---|---|
| PC | Windows 10 or 11 |
| Emulator | [MuMu Player](https://www.mumuplayer.com/), with **Root permission** turned on for the instance (instance Settings > Other; restart the instance after turning it on) |
| Game | The Japanese *FINAL FANTASY Record Keeper* app installed in the emulator (package `jp.mbga.a12019103.lite`) |
| Python | 3.11 or newer from [python.org](https://www.python.org/downloads/): tick **"Add python.exe to PATH"** in the installer |
| Git (recommended) | [Git for Windows](https://git-scm.com/download/win), for one-click updates |

## 1. Get Primer

With Git, in PowerShell or a Command Prompt:

```
git clone https://github.com/mharrell/primer.git
```

Without Git: on the GitHub page, **Code > Download ZIP**, then unzip it somewhere (not inside
Program Files). You won't get update notices.

## 2. Install (once)

Double-click **`Install.bat`** in the Primer folder. It checks Python, installs what Primer needs
into the folder (nothing system-wide), creates the proxy's certificate, and offers to build
Dr. Mog's English tutorial cards (it downloads the original cards from the game's image server and
redraws them on your PC; say yes unless you're short on time).

## 3. Play (every time)

1. Start MuMu and wait for the home screen.
2. Double-click **`Start Primer.bat`**. It finds the emulator, installs the certificate and points
   the emulator's internet at Primer (this has to be redone after every MuMu restart, so it does
   it every time), closes the game, and starts the proxy. You should see:

   ```
   emulator found on adb port 16384
   done: 127.0.0.1:16384 trusts mitmproxy and uses proxy 10.0.2.2:8080. ...
   Primer is running. Launch the game in the emulator. Keep this window open; close it to stop.
   [primer] Primer 0.2.0
   ```
3. Launch the game. Keep the Primer window open while you play.

If Windows Firewall asks about `mitmdump`, allow it on private networks.

## Stopping, and going back to normal

While the emulator is set up for Primer, it only has internet while Primer is running. To use the
emulator without Primer, double-click **`Turn off proxy.bat`**. (`Start Primer.bat` turns it back
on next time.)

## Updating

Double-click **`Update.bat`** (needs a Git clone), then close the Primer window and start it again.
Primer prints a line such as `[primer] 3 updates available ... run 'git pull'` when it starts and
there's something new; it never updates by itself.

## Sending back new text

Some text is only ever shown once (story scenes, first clears, tutorials), and Primer can only
translate what someone has seen. So while it runs, Primer keeps a note on your PC of any Japanese
it couldn't translate yet (`local/seen/text.jsonl`). To send it in:

1. Run **`Update.bat`** first, so text that's already been translated is left out.
2. Double-click **`Share new text.bat`**. It shows how many new strings there are and opens two things:
   a folder with a file named `primer-text-<date>.txt`, and a new issue on Primer's GitHub page.
3. Drag the file into the issue's text box and press **Submit new issue**. (No GitHub account?
   Send the file to the maintainer any other way you like.)

The file holds only game text and the screen it came from, one line per string: no account ids,
tokens, your account name (replaced with `{player}`) or other players' names and messages. It's
plain text, so you can open it and check before sending. GitHub issues are public. Each run only
includes what you haven't shared before (`Share new text.bat --all` for everything). To stop
Primer keeping the note at all, start it with `--set primer_seen=` (empty).

## Optional extras

- **Effect summaries with numbers.** Primer translates ability, soul break and relic descriptions
  itself. If you'd rather see the FFRK Community Database's short summaries ("BLK, Fire: One single
  attack (1.50)"), download that spreadsheet as `.xlsx` and run, in the Primer folder:

  ```
  .venv\Scripts\python tools\build_effects.py "C:\path\to\FFRK Community Database.xlsx"
  ```

  They're the community's work, so they aren't included in Primer; this builds them on your PC.
- **Tutorial cards later.** If you skipped them during install: `.venv\Scripts\python cards\build_cards.py`.
- **Several MuMu instances.** If more than one has the game, `Start Primer.bat` asks you to pick:
  run it from a Command Prompt as `"Start Primer.bat" -Port 16416` (the instance's adb port, shown
  in MuMu's multi-instance manager).

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| "We're not able to connect", endless loading | Primer isn't running, or MuMu was restarted since it started | close the game, run `Start Primer.bat`, launch the game again |
| No internet at all in the emulator | Primer isn't running | run `Start Primer.bat`, or `Turn off proxy.bat` to go back to normal |
| `no running MuMu instance found` | MuMu isn't started yet | start it, wait for the home screen, run again |
| `no root on 127.0.0.1:...` | root is off for that instance | instance Settings > Other > Root permission on, restart the instance, run again |
| `adb not found` | MuMu installed somewhere unusual | run from a Command Prompt: `"Start Primer.bat" -Adb "C:\path\to\adb.exe"` |
| `Python 3.11 or newer is needed` | Python missing, or not on PATH | install from python.org with "Add python.exe to PATH" ticked, run `Install.bat` again |
| Buttons, tabs or menus still Japanese | the page text loads when the game starts | fully close and relaunch the game |
| Primer window closed by itself | the PC ran low on memory, or an error | start it again; read the last lines it printed |

## What's translated

- Menus, buttons, tabs, help pages, news and Notices
- Hero, ability, soul break, relic, item and enemy names (Global app names where they exist)
- Ability, soul break and relic descriptions; missions; Relic Draw banners and details
- **Battles:** ability and soul break names and details, enemy names, special-score objectives,
  rewards and battle messages, shown in English without changing battle data
- Labyrinth, Magicite and Abyss dungeons, Power-up Dungeons, Kite's Exchange, most events
- Dr. Mog's feature tutorials (dialogue) and their illustrated cards (if built)
- Party labels (drawn in English over the label pictures)

Not yet: story scenes, most text inside pictures (banners, some buttons), a few result-screen labels.

## Feedback

Anything that looks wrong, reads oddly, overflows its box or is still Japanese where you'd expect
English: a screenshot plus where you were in the game is perfect. Mention the version from the
`[primer] Primer x.y.z` line. What changed between versions is in [CHANGELOG.md](../CHANGELOG.md).
