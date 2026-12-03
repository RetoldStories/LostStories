# Lost Stories offline server

An unofficial, fan-made server for **Code Geass: Lost Stories** (ロススト), the PC version played through DMM. It lets the game run on your own computer, without the official servers, so it can still be played once they are switched off.

> **Status: early and for testers.** The game starts, logs in with a ready-made test account and reaches the main menu. Several screens work, and many others do not exist yet (see [What works today](#what-works-today)). Setting it up takes some effort and changes your PC's security settings for as long as you use it (see [Read this first](#read-this-first)). If you are not comfortable following a longer guide, please wait for a later version.

This project is **not** affiliated with, endorsed by or connected to the makers or publishers of the game, or to DMM. It contains **no game files**: you need your own copy of the game, and the server only ever uses files you copy from it yourself. Our server never contacts the official game servers.

## What works today

- **Works:** the main menu, the profile, training, the gacha (with the real rates), the gacha exchange and history, the present box, deck formation, the shop, and the quest screens.
- **Battles:** built, but only for the two main-story quests whose battles we have recorded so far (4-24-3 and 4-24-4). Other quests cannot be fought yet.
- **Not built yet:** new accounts and the tutorial (you play with one ready-made test account), and most of the other menu screens.

The detailed, always-current list is on [Status and next steps](docs/introduction/00-progress.md). So far the whole setup was tested only on a separate test computer, not yet on an everyday PC: please tell us where the steps below went wrong.

## Read this first

The game only talks to its official address, `app.lost-stories.net`. To make it talk to our server instead, your PC has to be told two things:

1. **That address means your own PC.** We do this with one line in the Windows `hosts` file.
2. **Our security certificate is trusted.** The game connects over a secure connection, so it must trust the certificate our server shows.

The second point is a real security risk. **A certificate you trust is trusted for every website.** Whoever gets hold of its secret key (the file `cgls-ca.key`) could pretend to be any website, for example your bank, and your PC would believe it. We have not solved this yet ([issue 032](issues/032-local-ca-security.md)). So:

- Do this only on a PC you control, and only while you play.
- **Never share or upload anything from the folder `local\work\server\certs\`.**
- Follow [step 8](#8-undo-everything-when-you-are-done) when you are done. It removes the certificate and the hosts line again.

Other things to know:

- **Use the game's own program, not DMM Game Player, to start it** while the hosts line is set (step 7).
- **Never move or delete your original game files.** The server only reads them.
- **Your account.** Changing how a game connects can go against its terms of service. You use this at your own risk.
- **Your saved login.** The game remembers an account number on your PC. The test account may replace it. We have not tested this on a PC with a real account, so do not rely on the real account afterwards.
- **Let the game finish its downloads first.** The game loads much of its content from the official server on demand, and our server can only serve what is already on your PC. While the official server is still running, start the game normally and let it download everything it offers.
- This server is a **prototype**. Its Python part is meant to be rewritten in Rust later, so details will change.

## What you need

- A PC with **Windows 10 or 11**.
- **The game**, installed through DMM Game Player and started at least once, with its downloads finished.
- These free programs: [Git](https://git-scm.com/download/win) (it also brings OpenSSL, which we use to make the certificate), [Rust](https://rustup.rs/) and [Python 3.12](https://www.python.org/downloads/) with [uv](https://docs.astral.sh/uv/) and [hatch](https://hatch.pypa.io/).
- About 10 minutes for the first build, since Rust compiles the server's manager on first use.

## Step by step

Every command is typed into **PowerShell**. Open it from the Start menu. Commands marked *admin* need a PowerShell started with "Run as administrator".

### 1. Install the programs

Install Git, Rust, Python 3.12, uv and hatch from the links above. Close and reopen PowerShell afterwards so that it finds them.

### 2. Get the project

```powershell
git clone https://github.com/RetoldStories/LostStories.git
cd LostStories
```

All later commands are typed in this folder.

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

into a new folder of the project, `local\work\web\webcache-raw\live-<today's date>\Cache`. This only **copies**. The original stays as it is. The copy may contain private data from your account, so never share it.

### 5. Let the server prepare its data

```powershell
cargo manager bootstrap
```

It reads your copies and makes the lists the server needs. Some steps are still written in Python, and the command tells you which ones. For each one it reports, run the matching command from [Commands](docs/introduction/01-commands.md#build-its-data-and-certificate). The first run also downloads some programs, which can take a few minutes.

### 6. Make the certificate and trust it (admin)

```powershell
cargo manager certs
```

This writes the certificate to `local\work\server\certs\`. Then, in an **admin** PowerShell in the project folder, tell Windows to trust it and to send the game's address to your own PC:

```powershell
Import-Certificate -FilePath local\work\server\certs\cgls-ca.crt -CertStoreLocation Cert:\LocalMachine\Root
Add-Content C:\Windows\System32\drivers\etc\hosts "127.0.0.1  app.lost-stories.net"
```

After this, **delete the file `local\work\server\certs\cgls-ca.key`**. It is the part that makes the certificate dangerous, and Windows only needs the other file. (If you run `cargo manager certs` again later, it makes a new certificate, which you must trust again.)

### 7. Play

1. Start the server and leave its window open:
   ```powershell
   cargo manager serve
   ```
2. Start the game from its own program, not from DMM Game Player. Open PowerShell in the game's install folder (the one that holds `ロススト.exe`) and type:
   ```powershell
   .\ロススト.exe /access_token=x /viewer_id=1 /onetime_token=y
   ```
   Always use these same values, or the game forgets its account.

You should reach the main menu with the test account. To stop, close the game and press `Ctrl+C` in the server window.

### 8. Undo everything when you are done

In an **admin** PowerShell:

```powershell
Get-ChildItem Cert:\LocalMachine\Root | Where-Object Subject -eq 'CN=CGLS local test CA' | Remove-Item
(Get-Content C:\Windows\System32\drivers\etc\hosts) | Where-Object { $_ -notmatch 'app\.lost-stories\.net' } | Set-Content C:\Windows\System32\drivers\etc\hosts
ipconfig /flushdns
```

The first line removes the certificate, the second removes the hosts line. Afterwards your PC is as before, and the game goes back to the official address (as long as it still exists).

## Where to read more

- [Status and next steps](docs/introduction/00-progress.md): what works, what is planned.
- [Commands](docs/introduction/01-commands.md): every command in one place.
- [Project layout](docs/introduction/02-project-layout.md): what is in which folder.
- [Server documentation](server/docs/README.md): what the game expects from its server and how ours answers.
- [Recording the game for us](docs/introduction/60-capturing-for-contributors.md): how you can help with more game data.
- The whole documentation is a book (mdBook): run `mdbook build` and open `local/book/index.html`.

## Helping

Contributions are welcome, from sharing game data to code. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

The code and the documentation written for this project are under the [MIT license](LICENSE). The license does **not** cover the game, its files, its text or its images, which belong to their owners.
