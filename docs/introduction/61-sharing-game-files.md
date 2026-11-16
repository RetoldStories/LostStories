# Sharing game files: a guide for contributors

This guide is for players of Code Geass: Lost Stories (ロススト) on PC who want to give this project game files it does not have yet. A small Python script compares your installed game and its downloaded data with a list of the files we already have, and packs only the ones that are new or different. It needs no programming knowledge, and nothing has to be installed besides Python.

## Why this helps

The game downloads most of its content after you install it: pictures, sound, movies and the 3D data for characters and maps. Which files you have depends on the game version you play and on what the game downloaded for you. Files we lack, for example from a newer or older version, help us keep the game complete once the official servers are gone.

## What the script does and does not do

- **It only reads.** It changes nothing in your game folders and sends nothing over the internet. You decide what to do with the result.
- **It only touches game content:** the installed game (without its log file) and the downloaded game data. Everything that belongs to you is left out and never even opened:
  - the game's built-in browser profile (`Vuplex.WebView`), which holds your login, cookies and cached account data;
  - log files, crash reports and usage statistics.
- **It compares by checksum.** For every file, it computes a SHA-256 checksum (a fingerprint of the content) and looks it up in our list. Only files that are missing from our list, or whose content differs, are packed.

## What you need

- **Python 3.8 or newer** from <https://www.python.org/downloads/>. During setup, tick "Add python.exe to PATH".
- **The script** `collect_game_files.py` and **our file list** (a file named like `game-manifest-2026-11-16.tsv.gz`). You get both from the maintainer. Put them in one folder, for example `C:\lost-stories`.
- **Free disk space** for the result. Usually little, but after a game update it can be several GB.
- **The game closed** while the script runs, so no file changes during the comparison.

## The steps

1. **Find your game folder:** the folder that holds `ロススト.exe`. You chose it when you installed the game through the DMM Game Player.
2. **Open a command prompt in the script's folder:** open the folder in Explorer, click into the address bar, type `cmd` and press Enter.
3. **Run the script**, with your game folder in quotes:

   ```
   python collect_game_files.py game-manifest-2026-11-16.tsv.gz --game "C:\path\to\codegeass"
   ```

   It takes a few minutes: it reads about 27 GB. It reports its progress every 5,000 files.
4. **Look at the result** in the new folder `lost-stories-files`:
   - `report.tsv` lists every difference (open it with Excel or a text editor). *added* means you have a file we lack, *changed* means your copy differs from ours, *missing* means we have a file you lack (nothing to do).
   - `files.zip` holds `report.tsv` and all added and changed files. If there are none, no zip is made, and there is nothing to send.
5. **Send `files.zip` to the maintainer.**

Options, if you need them:

- `--list-only` only writes `report.tsv`, without packing files. Useful to see first how much there is.
- `--quick` is faster: it assumes that a downloaded data file with the same name and size is the same file. It can miss a few changed files.
- `--out <folder>` writes the result somewhere else. It must not be inside a game folder.

## If something goes wrong

- **"ロススト.exe not found"**: `--game` points at the wrong folder. It must be the folder that holds `ロススト.exe` itself.
- **"folder not found" for a folder under `AppData\LocalLow`**: the game has not downloaded its data on this Windows user yet. Start the game once and let it finish its downloads.
- **"is not a game manifest"**: the file list is damaged or the wrong file. Ask the maintainer for a new one.

## Background for the curious

The file list comes from the maintainer's own game, made with `cgls backup manifest` ([Our CLI and scripts](../tooling/51-cli.md#game-file-comparison-cglscontribcollect_game_filespy)). It lists every game content file with its path, size and checksum, and leaves out the same personal folders as the script, so it holds no account data either. The game's three locations and what they contain are explained in [Game data](../game/10-game-layout.md#the-three-locations). Capturing the game's network traffic is a separate task with its own guide: [Capturing game data](60-capturing-for-contributors.md).
