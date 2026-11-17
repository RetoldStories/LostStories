# Capturing game data: a guide for contributors

This guide is for anyone who plays Code Geass: Lost Stories (ロススト) on PC through DMM and wants to help this project. It needs no programming knowledge.

## What this is about

This project is building a **local replacement for the game's server**, so the game can still be played once the official servers are gone. To do that, we need to know exactly what the real server answers when you do something in the game: start a training, pull on a gacha, finish a battle, play the tutorial.

You can help by **recording these answers while you play normally**. This is called a *capture*. You play as usual; a small program on your PC writes down what the game and the server say to each other. Afterwards you run one command that removes your personal data, and you send us the result.

**What the capture does not do:** it does not change the game, does not send anything extra to the server, and does not touch your game files. It only listens. The server sees exactly the same requests as without it.

## Before you start: please read

- **Your account, your decision.** Recording the game's traffic may go against the game's terms of service, and we cannot promise it is without risk for your account. Only do this if you are fine with that.
- **The raw recording contains private data:** your login id, session tokens, your player name and ID, your chat messages and those of other players. **Never share the raw recording file (`.flows`).** Only share the cleaned export (step 6), and look through it first.
- **Only play normally.** mitmproxy can also change or repeat requests. **Never use those features** against the real server: that would be cheating, and it could get your account banned.
- **Remove the certificate afterwards** (step 7). While it is installed, mitmproxy could read your PC's secure connections, so it must not stay there.

## What you need

| What | Notes |
|---|---|
| Windows 10 or 11 | The game runs through DMM Game Player |
| The game, installed through DMM Game Player and working | Play it once normally first |
| **mitmproxy 12.3.1** | Free and open source: <https://mitmproxy.org> (source: <https://github.com/mitmproxy/mitmproxy>) |
| About 15 minutes for the setup | Only the first time |

### Installing mitmproxy

Either way works:

- **Easy way:** download the Windows installer from <https://mitmproxy.org/downloads/> (we use version 12.3.1) and install it. Afterwards the commands `mitmweb` and `mitmdump` should work in any PowerShell window. We have only tested the second way ourselves.
- **The way we did it** (needs [uv](https://docs.astral.sh/uv/)): in PowerShell, in a folder of your choice:

  ```powershell
  uv venv mitmproxy-env
  uv pip install --python mitmproxy-env mitmproxy==12.3.1
  ```

  Then the commands are `mitmproxy-env\Scripts\mitmweb.exe` and `mitmproxy-env\Scripts\mitmdump.exe`. Use those full paths in the steps below.

You also need the export script, [`export_capture.py`](../../cgls-tools/src/cgls/contrib/capture/export_capture.py), from this project (folder `cgls-tools/src/cgls/capture/`). Save it next to your recordings. It is short; you can read it to see exactly what it keeps and removes.

## The steps

All commands are for **PowerShell**. Make a folder for your recordings first, for example `C:\lost-stories-capture`, and work in it:

```powershell
mkdir C:\lost-stories-capture
cd C:\lost-stories-capture
```

### 1. Create mitmproxy's certificate (only the first time)

Run `mitmdump` once and stop it right away with **Ctrl+C**:

```powershell
mitmdump
```

This creates mitmproxy's own certificate in the folder `%USERPROFILE%\.mitmproxy`. **Never share that folder:** it contains the certificate's secret key.

### 2. Trust the certificate (for your Windows user only)

The game only talks to servers it trusts. This step makes it trust mitmproxy for the duration of the capture:

```powershell
Import-Certificate -FilePath "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.cer" -CertStoreLocation Cert:\CurrentUser\Root
```

Windows shows a security warning and asks whether to install the certificate. Click **Yes**.

### 3. Start the recording

Open PowerShell **as administrator** (right-click → "Run as administrator"), go to your folder, and start:

```powershell
cd C:\lost-stories-capture
mitmweb --mode "local:Vuplex WebView" --allow-hosts "app\.lost-stories\.net" --save-stream-file "training1.flows"
```

What this means:

- `--mode "local:Vuplex WebView"`: record only the game's built-in browser (the game's menus are a web page inside the game). Nothing else on your PC is touched, and you do not need to change any proxy settings.
- `--allow-hosts "app\.lost-stories\.net"`: only look inside the traffic of the game's server. DMM's login and everything else pass through untouched.
- `--save-stream-file "training1.flows"`: the file the recording goes into. Give each recording a name that says what you did, for example `tutorial.flows` or `gacha.flows`.

A browser tab opens with mitmweb's view. You can watch the requests appear there while you play, but you do not have to.

### 4. Play

Start the game through DMM Game Player as usual and **do what we asked for** (see [What we need](#what-we-need)). Take it slowly: it helps us if every step happens once and in a clear order.

Good habits:

- Note down what you did, in order (for example "started room 1 for 1 hour, finished early, collected").
- If something on screen shows numbers (levels, experience, items), a screenshot before and after helps us check the data.

### 5. Stop the recording

Close the game. Then go to the administrator PowerShell window and press **Ctrl+C**. The file `training1.flows` is now complete.

### 6. Make the shareable export

**Easier, if you also share game data:** the program from [Sharing game data](61-sharing-game-files.md) packs your recordings too, with the same cleaning and a little more (it also masks friends, guild members and players in rankings, and keeps the harmless shop calls). Put your `.flows` files into one folder and run `uv run collect_game_data.py --captures "<that folder>"`; the cleaned recordings end up in its `send-me.zip`. Then skip to step 7. The way below, with mitmproxy's own `mitmdump`, works as before.

This reads your recording **on your PC only** (it sends nothing) and writes a cleaned copy into a new folder:

```powershell
mitmdump -q -nr training1.flows -s export_capture.py --set export_dir=training1-shared
```

The folder `training1-shared` then contains one pair of files per game call, numbered in order, for example:

```
04_training_start.request.json     what the game sent
04_training_start.response.json    what the server answered
```

**What the export removes:**

| Removed | Why |
|---|---|
| All headers | They hold your login id, your session and the DMM tokens |
| Chat, payment, friend and guild calls | They contain other players' messages and names, or your purchases |
| Your user and player ID, your player name and comment, guild and chat room ids | Replaced by `MASKED` wherever they appear |
| Pictures, scripts and other static files | We have those already |

**Please look through it before sending.** Open a few files in a text editor (Notepad works) and search for your player name or ID. If anything personal is still in there, do not send it; tell us instead, and we will improve the script.

### 7. Remove the certificate

In an **administrator** PowerShell:

```powershell
certutil -user -delstore Root mitmproxy
```

Windows asks you to confirm the deletion: click **Yes**. Check that it is gone (this should print nothing):

```powershell
Get-ChildItem Cert:\CurrentUser\Root | Where-Object Subject -match 'mitmproxy'
```

### 8. Send us the export

Zip the export folder (for example `training1-shared`) and send it to the project maintainer, together with your notes from step 4. **Do not send** the `.flows` file or anything from `%USERPROFILE%\.mitmproxy`. You can delete the `.flows` file afterwards, or keep it private in case we have questions.

## What we need

These are the recordings that help most right now (updated 2026-11-15). Check [Progress and next steps](00-progress.md) for the current list.

**What matters most is what happens when you *do* something**, not when you only open a screen: we already have what most screens need to open, but hardly any of the server's answers to actions.

| Priority | What to record | Notes |
|---|---|---|
| High | **The tutorial with a brand-new account**, from the very first start to the main menu | Needs a new DMM account. This is the biggest gap: we have never seen what the server sends a new player |
| Medium | **A main story battle**, from the quest screen to the result screen | One event battle is all we have |
| Medium | **Actions on other screens:** levelling up or limit-breaking a pilot or KMF, buying in the shop, sending out and collecting an expedition, collecting mission rewards, an arena battle | Each action we see once tells us how the server changes an account |
| Low | **Training: collecting a room that has a bonus level of 1 or more**, with pilots whose rarity or type the bonus covers | Settles how the room bonuses enter the experience. Collect, collect all, finish early and reset themselves are not needed any more |
| Low | **Gacha:** a pull that gives a pilot of a character you do not have yet, a single pull, a pull with paid currency or a ticket, an exchange with gacha points; the details (詳細) popup of any **rate-up or step-up banner** | We have only seen 10-pulls with free currency, and the rates of the standard, ticket and selectable banners |
| Low | Anything else you do anyway, including ordinary training collects | Training results and item drops are random: many collects help us learn the odds |

**Already covered, no need to record again:** opening the screens of a normal account (47 screens), gacha 10-pulls with free premium currency (duplicates and one new pilot of an owned character), one event battle, starting, finishing early and collecting trainings without room bonuses.

## If something goes wrong

| Problem | What to do |
|---|---|
| The game shows connection errors while recording | The certificate is not trusted: repeat step 2. If it still fails, stop the recording; the game works normally again without it |
| mitmweb shows no requests | Check that PowerShell runs **as administrator** and that the game is started **after** mitmweb |
| `mitmdump` or `mitmweb` is "not recognized" | Use the full path to the program (see "Installing mitmproxy") |
| The export folder stays empty | The recording has no game calls: check in mitmweb that requests to `app.lost-stories.net` appeared |
| `certutil` says the certificate was not found | It is already removed; check with the `Get-ChildItem` command in step 7 |

## Background for the curious

- How we captured our own sessions and what came out: [The web app](../server/36-web-app.md#captures-of-the-games-traffic).
- What the captures taught us so far, for example how training experience works: [Training](../../offline-server/docs/42-training.md) (in the server's documentation).
