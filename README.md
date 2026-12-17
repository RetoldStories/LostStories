# Lost Stories offline server

An unofficial, fan-made server for **Code Geass: Lost Stories** (ロススト), the PC version. It lets the game run on your own computer, without the official servers, so it can still be played once they are switched off.

> **Written by Claude.** This README, like most of the code and documentation in this repository, was written by Claude (an AI model made by Anthropic) and checked by the project owner. It will be rewritten without Claude once the current prototype is complete and its main functionality has been tested.

> **Status: early and for testers.** The game starts, logs in with a ready-made test account and reaches the main menu. Many screens are built, but most were not tried in the game yet, and a few do not exist yet (see [Progress](#progress)). Setting it up takes some effort and changes your PC's security settings for as long as you use it (see [Read this first](#read-this-first)). If you are not comfortable following a longer guide, please wait for a later version.

This project is **not** affiliated with, endorsed by or connected to the makers or publishers of the game. It contains **no game files**: you need your own copy of the game, and the server only ever uses files you copy from it yourself. Our server never contacts the official game servers.

## Contents

- [Progress](#progress): what works, what is built, what is missing
- [Quick start](#quick-start)
  - [What you need](#what-you-need)
  - [Steps 1 to 9](#1-install-the-programs): install, get the project, configure, prepare, certificate, plugin, play, undo
- [Read this first](#read-this-first): the security risk and what to know
- [Where to read more](#where-to-read-more)
- [Helping](#helping) and [License](#license)

## Progress

*Last updated 2026-12-06.* Rough estimate, without battles: **28%** of the menu areas work and were tried in the game, **56%** are built but not tried in the game yet, and **17%** are still missing (rounded, so the three add up to 101). It counts 18 areas of the same weight (small things like chat are not counted), so it is a guide, not a measurement.

**Works and was tried in the game (5 of 18):**

1. Main menu and profile
2. Training
3. Gacha (with the real rates) and the gacha exchange
4. Present box
5. Deck formation

**Built from recordings, not tried in the game yet (10 of 18):**

1. Quest screens, including the daily quests
2. Daily login bonus
3. Free gacha pulls and the gacha history
4. Shop
5. Pilot upgrades: experience, trust, limit break, features and revision
6. Pilot costumes
7. Missions (all lists; the guild and arena ones stay at 0)
8. Expeditions (the permanent areas; the event areas are missing)
9. KMF screens (the development, conversion and archive calls come from the game's code only)
10. Profile settings (name, comment, sex, birthday, emblem, BGM, background, home KMFs; from the game's code only)

**Not built yet (3 of 18):**

1. Arena
2. Guilds
3. New accounts and the tutorial (you play with one ready-made test account)

**Battles** are not in the numbers. They are built, but only for quests whose battles we have recorded: 1,348 quests so far (2026-12-07), among them all 984 main-story quests, the daily quests, most side and entangle quests and the ten stages of one expedition area. 681 recordable battles are still open (674 of them challenge quests); other quests cannot be fought yet. All the server's data preparation (`cargo manager bootstrap`) now runs in Rust; only the server itself is still the Python prototype.

"Built" means written from recordings and the game's own code, so some details are still educated guesses until they are tried in the game. The detailed, always-current list is on [Status and next steps](docs/introduction/00-progress.md). So far the whole setup was tested only on a separate test computer, not yet on an everyday PC: please tell us where the steps above went wrong, in an [issue](https://github.com/RetoldStories/LostStories/issues).

## Quick start

> **Before you start:** this changes your PC's security settings (a trusted certificate) for as long as you use it, and the add-on install is not finished for everyone yet ([issue 64](issues/064-package-the-plugin-install.md)). Read [Read this first](#read-this-first) once, then follow the steps. Step 9 undoes everything.

### What you need

- A PC with **Windows 10 or 11**.
- **The game**, installed and started at least once, with its downloads finished.
- These free programs: [Git](https://git-scm.com/download/win) (it also brings OpenSSL, which we use to make the certificate), [Rust](https://rustup.rs/) and [Python 3.12](https://www.python.org/downloads/) with [uv](https://docs.astral.sh/uv/) and [hatch](https://hatch.pypa.io/).
- The plugin, `CglsRedirect.dll`, from the [latest plugin release](https://github.com/RetoldStories/LostStories/releases) (a pre-release for now).
- [BepInEx 5.4.23.6](https://github.com/BepInEx/BepInEx/releases/tag/v5.4.23.6), the file `BepInEx_win_x64_5.4.23.6.zip`.
- About 10 minutes for the first build, since Rust compiles the server's manager on first use.

Every command is typed into **PowerShell**. Open it from the Start menu. Commands marked *admin* need a PowerShell started with "Run as administrator".

### Before you start: back up the game

**Make a backup before you test anything.** The official servers are down, so a game file that gets lost or damaged can never be downloaded again. Close the game, then copy these three folders to another drive (together about 27 GB):

- the game's install folder (the one that holds `ロススト.exe`);
- `C:\Users\<your name>\AppData\LocalLow\dmm\ロススト`, the sound, videos and your saved login;
- `C:\Users\<your name>\AppData\LocalLow\Unity\dmm_ロススト`, the downloaded game content.

Keep the copy until you are done testing. The second folder also holds private data from your account, so never share the backup. More on the three folders: [Game layout](docs/game/10-game-layout.md#the-three-locations).

### 1. Install the programs

Install Git, Rust, Python 3.12, uv and hatch from the links above. Close and reopen PowerShell afterwards so that it finds them.

### 2. Get the project

```powershell
mkdir LostStories
cd LostStories
git clone https://github.com/RetoldStories/LostStories.git legacy
cd legacy
```

All later commands are typed in the folder `LostStories\legacy`. The project keeps its data (web copies, certificates, the game data the server reads) beside it, in `LostStories\data`, so that nothing private can end up in the repository.

### 3. Tell the server where your game is

The server reads its settings from `server\server.toml`. This file is yours: Git ignores it, so your changes never end up in the project. Start from the example:

```powershell
Copy-Item server\server.example.toml server\server.toml
notepad server\server.toml
```

Change these:

- In the `[server]` section, set `host = "127.0.0.1"`. This makes the server listen on your own PC only.
- Find the two lines that start with `addressables` and `raw_data`. Replace `<user>` with your Windows user name, so that they point to the game's data folder, for example `C:/Users/Anna/AppData/LocalLow/dmm/ロススト/raw_data`.

Save the file.

### 4. Copy the web pages the game shows

The game shows many of its screens as web pages, and the server needs a copy of them. Close the game, then copy this folder:

```
C:\Users\<your name>\AppData\LocalLow\dmm\ロススト\Vuplex.WebView\chromium-cache\Cache
```

into a new folder next to the project, `..\data\sources\webcache\live-<today's date>\Cache`. This only **copies**. The original stays as it is. The copy may contain private data from your account, so never share it.

### 5. Let the server prepare its data

```powershell
hatch env create server
cargo manager bootstrap
```

The first command sets up the Python part of the server (it downloads a few Python packages). The server needs it to run, so do not skip it. The second reads your copies and makes the lists the server needs. The first run can take a few minutes.

### 6. Make the certificate and trust it (admin)

```powershell
cargo manager certs app.lost-stories.net 127.0.0.1
```

This writes the certificate to `..\data\server\certs\`. Then, in an **admin** PowerShell in the project folder, tell Windows to trust it:

```powershell
Import-Certificate -FilePath ..\data\server\certs\cgls-ca.crt -CertStoreLocation Cert:\LocalMachine\Root
```

After this, **delete the file `..\data\server\certs\cgls-ca.key`**. It is the part that makes the certificate dangerous, and Windows only needs the other file. (If you run `cargo manager certs` again later, it makes a new certificate, which you must trust again.)

### 7. Install the loader and the plugin

Download `CglsRedirect.dll` from the [latest plugin release](https://github.com/RetoldStories/LostStories/releases). (Developers can build it themselves: `dotnet build plugins\CglsRedirect -c Release` with the .NET SDK, and a copy of the game's folder `ロススト_Data\Managed` in `..\data\research\game\managed`.)

Then, with the game closed, put these into the game's install folder (the one that holds `ロススト.exe`):

1. The contents of `BepInEx_win_x64_5.4.23.6.zip`, so that `winhttp.dll` and the folder `BepInEx` sit next to `ロススト.exe`.
2. The downloaded `CglsRedirect.dll` in `BepInEx\plugins\`.
3. **The complete core libraries.** This is the step we have not solved. BepInEx does not start with the game's stripped `mscorlib.dll`, `System.dll` and `System.Core.dll`. It needs complete copies from the same Unity version family (2021.3), placed in `BepInEx\corlib\`, and the line `dll_search_path_override = BepInEx\corlib` in `doorstop_config.ini`. We tested with copies taken from another Unity program on our own PC. They are Unity's files, so we cannot include them, and we have no instructions yet for getting them any other way. [Issue 064](issues/064-package-the-plugin-install.md) is about this. Until it is solved, only people who can get those files themselves can finish this step. Details: [BepInEx and our plugins](docs/tooling/53-bepinex.md#the-games-stripped-core-libraries).

Start the game once from the folder and close it again, so that the plugin writes its settings file `BepInEx\config\cgls.redirect.cfg`. Its default, `Host = 127.0.0.1`, is right for the steps here (from plugin 0.3.1; with 0.3.0 you must set it yourself).

### 7b. If the plugin does not work: a hosts entry instead (admin)

The plugin is the way we develop for. If you cannot get it to run (for example because of the core libraries in step 7), you can send the game to our server through Windows instead: a line in the *hosts file* makes `app.lost-stories.net` point to your own PC. The game itself stays unchanged. This worked in our tests on 2026-11-13. You still need the certificate from step 6.

Skip step 7, or if you already installed BepInEx, switch it off (`enabled = false` in `doorstop_config.ini`). Then, in an **admin** PowerShell in the project folder:

```powershell
Copy-Item C:\Windows\System32\drivers\etc\hosts ..\data\backup\hosts.bak
Add-Content C:\Windows\System32\drivers\etc\hosts "`r`n127.0.0.1  app.lost-stories.net"
ipconfig /flushdns
```

The first line keeps a copy of your hosts file, the second adds the redirect, the third makes Windows forget the old address. Check it:

```powershell
Resolve-DnsName app.lost-stories.net
```

It must show `127.0.0.1`. Then continue with step 8. As long as the line is there, every program on your PC that asks for `app.lost-stories.net` reaches our server instead. [Step 9](#9-undo-everything-when-you-are-done) removes it again.

### 8. Play

1. Start the server and leave its window open:
   ```powershell
   cargo manager serve
   ```
2. Start the game from its own program. Open PowerShell in the game's install folder and type:
   ```powershell
   .\ロススト.exe /access_token=x /viewer_id=1 /onetime_token=y
   ```
   Always use these same values, or the game forgets its account.

You should reach the main menu with the test account. To stop, close the game and press `Ctrl+C` in the server window.

### 9. Undo everything when you are done

In an **admin** PowerShell, remove the certificate:

```powershell
Get-ChildItem Cert:\LocalMachine\Root | Where-Object Subject -eq 'CN=CGLS local test CA' | Remove-Item
```

If you used the hosts entry (step 7b), put your hosts file back in the same admin PowerShell, in the project folder:

```powershell
Copy-Item ..\data\backup\hosts.bak C:\Windows\System32\drivers\etc\hosts
ipconfig /flushdns
```

(Or open `C:\Windows\System32\drivers\etc\hosts` in Notepad as administrator and delete only the line `127.0.0.1  app.lost-stories.net`.)

Then switch the add-on off: in the game's install folder, set `enabled = false` in `doorstop_config.ini`, or delete `winhttp.dll`. To remove it completely, also delete the folder `BepInEx` and the files `doorstop_config.ini` and `.doorstop_version`. Afterwards the game goes back to the official address (as long as it still exists).

## Read this first

The game only talks to its official address, `app.lost-stories.net`. To make it talk to our server instead, two things have to change on your PC:

1. **The game must be sent to our server.** A small add-on for the game, our *plugin*, does this. It needs a loader called BepInEx next to the game's program. Nothing in the game's own files is changed: the loader and the plugin are extra files that you can delete again. If the plugin does not work for you, a line in Windows' hosts file does the same job ([step 7b](#7b-if-the-plugin-does-not-work-a-hosts-entry-instead-admin)); it still needs the certificate.
2. **Our security certificate must be trusted.** The game connects over a secure connection, so Windows must trust the certificate our server shows.

The second point is a real security risk. **A certificate you trust is trusted for every website.** Whoever gets hold of its secret key (the file `cgls-ca.key`) could pretend to be any website, for example your bank, and your PC would believe it. We have not solved this yet ([issue 032](issues/032-local-ca-security.md)). So:

- Do this only on a PC you control, and only while you play.
- **Never share or upload anything from the folder `..\data\server\certs\`.**
- Follow [step 9](#9-undo-everything-when-you-are-done) when you are done. It removes the certificate and the add-on again.

**The add-on is the hard part, and it is not packaged yet.** The game ships stripped-down copies of some Windows programming libraries, and BepInEx only starts with the complete ones. We cannot hand those files out, so [step 7](#7-install-the-loader-and-the-plugin) tells you what is needed and where we are stuck ([issue 064](issues/064-package-the-plugin-install.md)). Please read it before you start.

Other things to know:

- **Start the game from its own program** (step 8).
- **Never move or delete your original game files.** The server only reads them.
- **Your account.** Changing how a game connects can go against its terms of service. You use this at your own risk.
- **Your saved login.** The game remembers an account number on your PC. The test account may replace it. We have not tested this on a PC with a real account, so do not rely on the real account afterwards.
- **Our server can only serve what is already on your PC.** The game loaded much of its content from the official server on demand, and the official servers are down, so anything your game never downloaded is missing. That is also why you [back up the game first](#before-you-start-back-up-the-game).
- This server is a **prototype**. Its Python part is meant to be rewritten in Rust later, so details will change.

## Where to read more

- [Status and next steps](docs/introduction/00-progress.md): what works, what is planned.
- [Commands](docs/introduction/01-commands.md): every command in one place.
- [Project layout](docs/introduction/02-project-layout.md): what is in which folder.
- [Server documentation](server/docs/README.md): what the game expects from its server and how ours answers.
- [Recording the game for us](docs/introduction/60-capturing-for-contributors.md): how you can help with more game data.
- The whole documentation is a book (mdBook): run `mdbook build` and open `book/index.html`.

## Helping

Contributions are welcome, from sharing game data to code. See [CONTRIBUTING.md](CONTRIBUTING.md). To test the server in the game, see [TESTING.md](TESTING.md): what to try in each part and how to report it.

## License

The code and the documentation written for this project are under the [MIT license](LICENSE). The license does **not** cover the game, its files, its text or its images, which belong to their owners.
