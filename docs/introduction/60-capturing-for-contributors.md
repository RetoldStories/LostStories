# Capturing game data: a guide for contributors

This guide is for anyone who plays Code Geass: Lost Stories (ロススト) on PC and wants to help this project. It needs no programming knowledge.

## What this is about

This project is building a **local replacement for the game's server**, so the game can still be played once the official servers are gone. To do that, we need to know exactly what the real server answers when you do something in the game: start a training, pull on a gacha, finish a battle, play the tutorial.

You can help by **recording these answers while you play normally**. This is called a *capture*. You play as usual; a small program on your PC writes down what the game and the server say to each other. Afterwards our contributor program removes your personal data and packs the result, and you send us that. This guide covers the recording; packing is part of [Sharing game data](61-sharing-game-data.md).

**What the capture does not do:** it does not change the game, does not send anything extra to the server, and does not touch your game files. It only listens. The server sees exactly the same requests as without it.

## Before you start: please read

- **Your account, your decision.** Recording the game's traffic may go against the game's terms of service, and we cannot promise it is without risk for your account. Only do this if you are fine with that.
- **The raw recording contains private data:** your login id, session tokens, your player name and ID, your chat messages and those of other players. **Never share the raw recording file (`.flows`).** Only share the cleaned `send-me.zip` (step 6), and look through it first.
- **Only play normally.** mitmproxy can also change or repeat requests. **Never use those features** against the real server: that would be cheating, and it could get your account banned.
- **Remove the certificate afterwards** (step 7). While it is installed, mitmproxy could read your PC's secure connections, so it must not stay there.

## What you need

| What | Notes |
|---|---|
| Windows 10 or 11 | The game runs |
| The game, installed and working | Play it once normally first |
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

To clean and pack your recordings you also need the contributor package and uv from [Sharing game data](61-sharing-game-data.md).

## The easy way

The contributor package's `setup.ps1` does steps 1 to 8 below with an explanation and a y/n question before each: `powershell -ExecutionPolicy Bypass -File .\setup.ps1 -TrustCertificate` once, `powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Record` (installs mitmproxy if needed, opens the administrator window itself, packs the recording, offers to remove the certificate) and `powershell -ExecutionPolicy Bypass -File .\setup.ps1 -RemoveCertificate`. The steps below are what it does, for doing it by hand.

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
- `--allow-hosts "app\.lost-stories\.net"`: only look inside the traffic of the game's server. Everything else passes through untouched.
- `--save-stream-file "training1.flows"`: the file the recording goes into. Give each recording a name that says what you did, for example `tutorial.flows` or `gacha.flows`.

A browser tab opens with mitmweb's view. You can watch the requests appear there while you play, but you do not have to.

### 4. Play

Start the game as usual and **do what we asked for** (see [What we need](#what-we-need)). Take it slowly: it helps us if every step happens once and in a clear order.

Good habits:

- Note down what you did, in order (for example "started room 1 for 1 hour, finished early, collected").
- If something on screen shows numbers (levels, experience, items), a screenshot before and after helps us check the data.

### 5. Stop the recording

Close the game. Then go to the administrator PowerShell window and press **Ctrl+C**. The file `training1.flows` is now complete.

### 6. Clean and pack the recording

Use the program from [Sharing game data](61-sharing-game-data.md). It reads your recordings **on your PC only** (it sends nothing; mitmproxy is not needed for this step). In the folder where you unpacked the contributor package, run:

```powershell
uv run collect_game_data.py --captures "C:\lost-stories-capture"
```

It packs every `.flows` file in that folder, together with any other game data you have and we lack, into `lost-stories-data\send-me.zip`. Add `--no-files --no-cache` to pack only the recordings. Inside the zip, the folder `captures\training1` then holds one pair of files per game call, numbered in order, for example:

```
04_training_start.request.json     what the game sent
04_training_start.response.json    what the server answered
```

**What the program removes:**

| Removed | Why |
|---|---|
| All headers | They hold your login id, your session and the tokens |
| Chat, login, account and password changes, SNS links, payments, device reports | They contain other players' messages, your login or your purchases |
| Every person's ids, and the names and comments of you, your friends, guild members and players in rankings | Replaced by `MASKED` wherever they appear |
| Anything still holding your own name or ids | Left out as a last check, and counted in `report.txt` |
| Pictures, scripts and other static files | We have those already |

**Please look through it before sending.** Open a few files from the zip in a text editor (Notepad works) and search for your player name or ID. If anything personal is still in there, do not send it; tell us instead, and we will improve the program.

### 7. Remove the certificate

In an **administrator** PowerShell:

```powershell
certutil -user -delstore Root mitmproxy
```

Windows asks you to confirm the deletion: click **Yes**. Check that it is gone (this should print nothing):

```powershell
Get-ChildItem Cert:\CurrentUser\Root | Where-Object Subject -match 'mitmproxy'
```

### 8. Send us the result

Upload `send-me.zip` to a file hoster of your choice, for example MEGA or MediaFire, and send the download link to the project maintainer, together with your notes from step 4. Set the link so that only people who have it can open it, and do not post it in public. Delete the file from the hoster once the maintainer has it. **Do not send** the `.flows` file or anything from `%USERPROFILE%\.mitmproxy`. You can delete the `.flows` file afterwards, or keep it private in case we have questions.

## What we need

These are the recordings that help most right now (updated 2026-11-30). The same list is in the contributor package's `README.txt`.

**What matters most is what happens when you *do* something**, not when you only open a screen: we already have what most screens need to open, but hardly any of the server's answers to actions.

| Priority | What to record | Notes |
|---|---|---|
| High | **Battles of as many quests as you can:** open a quest, start the battle, wait for the battle screen, then retire | Our server can start a battle only for the 35 quests we have captured (2 of the main story: 4-24-3 and 4-24-4, 3 event quests and all 30 daily quests); it refuses every other quest ([I-034](../../issues/034-battle-data-gaps.md)). **You do not have to play or win:** everything about the battle (waves, enemies, drops) is already in the answer to the battle's start (`battle/start`), which arrives before the fight begins. Retiring works (checked 2026-11-30: the game sends a normal retire and the server answers with almost nothing) and should cost no stamina. Quests you have not cleared yet work too. Say in your notes which battle you retired, skipped or won |
| High | **The tutorial with a brand-new account**, from the very first start to the main menu | Needs a new account. We have never seen what the server sends a new player; new accounts come last, but this is the biggest gap |
| Medium | **Actions on other screens:** levelling up or limit-breaking a pilot or KMF, buying in the shop, sending out and collecting an expedition, collecting mission rewards, an arena battle | Each action we see once tells us how the server changes an account |
| Medium | **Gacha pulls we have not seen:** a rate-up or step-up banner (also its details (詳細) popup), a pilot of a character you do not have yet, a single pull, a pull with paid currency or a ticket, an exchange with gacha points | Our rates for these are guesses ([I-039](../../issues/039-gacha-banner-rates.md)) |
| Low | **One gacha exchange and receiving one present** from the present box | Our answers are built from the web app's code, and the present's comment text is made up ([I-041](../../issues/041-exchange-present-box-answers.md)) |
| Low | **Training: collecting a room that has a bonus level of 1 or more**, with pilots whose rarity or type the bonus covers | Settles how room bonuses enter the experience ([I-038](../../issues/038-training-room-bonus.md)) |
| Medium | **Skips of quests you have already cleared**, the same quest several times | A skip rolls the drops without a battle, so many skips show the drop chances ([I-050](../../issues/050-battle-drop-rates.md)). It gives no quest data: it comes on top of entering and retiring, not instead |
| Medium | **A few fully played wins**, above all the first clear of a quest or of a quest type we lack | Only the end of a battle shows what the server pays for a win and which drops you collected ([I-037](../../issues/037-first-clear-rank-reward.md)) |
| Low | **Many ordinary training collects** | Training results are random: only many samples show the odds |
| Low | **A first clear of a quest without finishing all its missions** | Shows whether the first-clear reward depends on the missions ([I-037](../../issues/037-first-clear-rank-reward.md)) |

**Already covered, no need to record again:** opening the screens of a normal account (47 screens), gacha 10-pulls with free premium currency (duplicates and one new pilot of an owned character), the 5 battles above, starting, finishing early and collecting trainings without room bonuses.

## If something goes wrong

| Problem | What to do |
|---|---|
| The game shows connection errors while recording | The certificate is not trusted: repeat step 2. If it still fails, stop the recording; the game works normally again without it |
| mitmweb shows no requests | Check that PowerShell runs **as administrator** and that the game is started **after** mitmweb |
| `mitmdump` or `mitmweb` is "not recognized" | Use the full path to the program (see "Installing mitmproxy") |
| `report.txt` shows no calls for a recording | The recording has no game calls: check in mitmweb that requests to `app.lost-stories.net` appeared |
| `certutil` says the certificate was not found | It is already removed; check with the `Get-ChildItem` command in step 7 |

## Background for the curious

- How we captured our own sessions and what came out: [The web app](../server/36-web-app.md#captures-of-the-games-traffic).
- What the captures taught us so far, for example how training experience works: [Training](../../server/docs/42-training.md) (in the server's documentation).
