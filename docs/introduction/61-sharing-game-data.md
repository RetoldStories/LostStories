# Sharing game data: a guide for contributors

This guide is for players of Code Geass: Lost Stories (ロススト) on PC who want to give this project game data it does not have yet. A small program compares your game with lists of what we already have and packs only what is new or different into one file, `send-me.zip`. It never includes your personal account data. It needs no programming knowledge and one free program, uv. The same instructions, as plain text, are in the `README.txt` that comes with the program.

## Why this helps

The game downloads most of its content after you install it, and the game's server sends a lot more while you play: the quest and story definitions, events, shop and gacha lists. Which of this you have depends on how far you have played, what you have opened and which version you played. Everything we lack helps keep the game playable once the official servers are gone: our own offline server can only offer the quests and lists it knows.

## What the program does and does not do

- **It only reads, and sends nothing.** It changes nothing in your game folders and sends nothing over the internet. It writes a report and `send-me.zip` on your PC; you decide whether to send it.
- **Two parts, each compared with a list from the maintainer:**
  - **Game files:** the installed game (without its log file) and the downloaded game data (pictures, sound, movies, 3D data). For every file it computes a SHA-256 checksum (a fingerprint of the content). Files missing from our list, or whose content differs, are packed.
  - **The web cache:** the game's built-in browser keeps a copy of the pages the game's server sent. The program reads only that cache folder, never the cookies, login and browser storage beside it, and from it only game data: the game's web pages and pictures, game lists (events, shop, gacha, missions and so on), and the definitions of quests and story chapters.
- **Never included:** your account. A list is left out if its name says it is account data or if it contains any account field (user ids, player names). Quest definitions are taken out of your quest rows without the rows themselves (your progress, dates). As a last check, every item that contains your own player name, comment or ids is left out, and the report says how many items that were. Logs, crash reports and usage statistics are never read.

## What you need

- **A Windows PC** with the game installed and played at least once.
- **uv**, a free, open-source program by the company Astral (<https://docs.astral.sh/uv/>, source: <https://github.com/astral-sh/uv>). It downloads the right Python and the one package the program needs (brotli, Google's compression library) by itself, and keeps them in its own folder. Nothing else is installed. The exact versions (Python 3.12, brotli 1.2.1) and their checksums are fixed in the file `collect_game_data.py.lock`, so everyone gets the same, checked files. If you already have Python, you can do without uv (see below).
- **The package from the maintainer:** a zip with the program `collect_game_data.py`, its lock file `collect_game_data.py.lock`, `README.txt` and our lists (`known-web-data-<date>.json.gz`, and `game-manifest-<date>.tsv.gz` if the game files are to be compared).
- **An internet connection** for the first run, and some free disk space: little for the web cache, several GB after a game update for the game files.

## The steps

1. **Install uv, once.** Open Windows PowerShell (Start, type "powershell") and run `winget install --id=astral-sh.uv -e`. Without winget, the official installer is `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`. Close the window afterwards.
2. **Close the game.**
3. **Unpack the package** to a simple folder, for example `C:\lost-stories`, not inside the game's folder.
4. **Run the program:** open the folder in Explorer, click into the address bar, type `cmd` and press Enter. In the black window, type:

   ```
   uv run collect_game_data.py
   ```

   The first time, uv first fetches Python and brotli (a minute or two). The program finds the game. Comparing the game files reads all of them (about 27 GB, 10 to 30 minutes); the web cache takes seconds.
5. **Look at the result** in the new folder `lost-stories-data`:
   - `report.txt` says in plain words what was found: how many game files, web files, list entries, quests and chapters are new.
   - `report.tsv` lists every game file difference: *added* (you have it, we do not), *changed* (your copy differs), *missing* (we have it, you do not; nothing to do).
   - `send-me.zip` holds the report and everything new. If nothing is new, there is no zip and nothing to send.
6. **Upload `send-me.zip` to a file hoster of your choice**, for example MEGA or MediaFire, **and send the download link to the maintainer.** Set the link so that only people who have it can open it, and do not post it in public.

Options, added to the line in step 4:

- `--game "D:\Games\codegeass"` if the program cannot find your game folder (the folder that holds `ロススト.exe`).
- `--no-files` reads only the web cache (seconds); `--no-cache` compares only the game files.
- `--quick` compares game files faster: a downloaded data file with the same name and size counts as the same file. It can miss a few changed files.
- `--list-only` writes the reports without packing anything.
- `--out <folder>` writes the result somewhere else. It must not be inside a game folder.
- `--version` shows the program's version. It is also in `report.txt` and in `send-me.zip`, so the maintainer knows which version made it.

**Without uv:** with Python 3.12 installed, run `python -m pip install brotli` once, then `python collect_game_data.py`. Without brotli the program still compares the game files and says the web cache was skipped.

**The easy way (since 2026-11-21):** the package also holds `setup.ps1`, a guided PowerShell script that installs uv, runs the program and, if wanted, sets up recording. Since 2026-12-07 it is the package's one entry point: it opens with a menu that also saves what a player's account holds (private, for players whose game has not been updated to the memorial version), backs up the game or the player's own data, and restores either. It explains every step and asks y/n before it changes anything; `-WhatIf` shows what it would do. Start it with `powershell -ExecutionPolicy Bypass -File .\setup.ps1`. The steps above are what it does by hand.

## Recordings (optional, for people who use mitmproxy)

**In the package since 2026-11-21 (script 0.2.0):** the package's `README.txt` explains the whole recording, step by step (it needs administrator rights and mitmproxy's certificate, which must be removed afterwards), so contributors do not need this repository. This guide and [Capturing game data](60-capturing-for-contributors.md) are the long form.

**Why recordings are needed:** when the game opens a screen, it asks the server for that screen's data, and the web cache keeps a copy; that is what the program reads anyway. But when you *do* something (start or finish a battle, watch a story episode, pull the gacha, train, buy), the server answers with the result, and those answers are never stored on your PC. Only they hold the contents of each battle (enemy waves, their real strength, skills and behaviour, traps, which enemies drop something), the results of battles (rewards, drops, experience, first-clear and mission rewards, stamina), what an episode, a training or a quest gives and what opens next, and the real results of pulls, exchanges and purchases. The game's own files contain none of it, so without it battles cannot be rebuilt once the official server is gone. It has to be recorded with mitmproxy, a free program that saves the game's traffic into a `.flows` file. How to record is explained in [Capturing game data](60-capturing-for-contributors.md); this program then cleans and packs the recordings. **A `.flows` file holds private data (your login id, tokens, player name, chat): never send it itself.**

The program packs recordings safely: put your `.flows` files into one folder and add `--captures "C:\lost-stories\recordings"` (that folder) to the line in step 4. It keeps only the game's requests and answers, never the headers; leaves out chat, payments, login and device reports; and masks every person: all ids, and the names and comments of you, your friends, guild members and players in rankings. Anything still holding your own name or ids is left out and counted in the report. The cleaned recordings go into `send-me.zip`. mitmproxy is only needed to record, not for this step.

## If something goes wrong

- **"'uv' is not recognized"**: uv is not installed yet, or the window was opened before it was. Install it (step 1) and open a new window.
- **"Game files skipped: the game folder was not found"**: pass it with `--game`.
- **"folder not found" for a folder under `AppData\LocalLow`**: the game has not downloaded its data on this Windows user yet. Start the game once and let it finish its downloads.
- **"Web cache skipped: no cache found"**: the game has not been played on this Windows user. Play it once, close it, and run again.
- **"is not a game manifest" or "is not a list of known web data"**: a list is damaged or the wrong file. Ask the maintainer for a new package.

## Background for the curious

The maintainer builds the package with `cgls contrib pack` and merges what you send with `cgls contrib merge` ([Our CLI and scripts](../tooling/51-cli.md#contributor-package-cglscontribcollect_game_datapy-cgls-contrib)). The lists hold only paths and checksums, no content and no account data. The game's three locations and what they contain are explained in [Game data](../game/10-game-layout.md#the-three-locations). Recording the game's network traffic is a separate task with its own guide: [Capturing game data](60-capturing-for-contributors.md).
