# Commands

This page collects the commands used most, in one place. Each section links to the page with the details; when a command changes, update it there and here.

Shells: "admin" means a PowerShell started as administrator. Everything else runs in a normal PowerShell. "Guest" means inside the test VM.

## Run the offline server

From `<repo>`:

```powershell
cargo manager serve
```

Stop it with `Ctrl+C`. It reads `server/server.toml`, your own copy of `server/server.example.toml` (git ignores the copy, so your paths stay private; replace `<user>` in it with your Windows user name). The example is set up for the test VM: it listens on `192.168.250.1:443` with HTTPS, using the certificate in `local/work/server/certs/`, and with the fixed user on. Logs go to the console, `data/server.log`, and on route B `data/game.log`.
Stop it with `Ctrl+C`. It reads `server.toml`. That file is set up for the test VM: it listens on `192.168.250.1:443` with HTTPS, using the certificate in `local/work/server/certs/`, and with the fixed user on. Logs go to the console, `data/server.log`, and `data/game.log`.

| Variant | Command |
|---|---|
| Only on this PC, plain HTTP (quick check in a browser) | `cargo manager serve --host 127.0.0.1 --port 8080 --http` |
| Other settings file | `cargo manager serve --server-config other.toml` |
| Make the fixed account again from scratch | `cgls-manager user delete` (server stopped; `cgls-manager` is the Rust CLI of `server/manager/`) |
| All options | `cargo manager serve --help` |

`192.168.250.1` exists only while the VM's internal switch is up. If the server cannot bind to it, use `127.0.0.1`. Details: [Design and status](../../server/docs/40-our-server.md), the docstrings of `server/prototype/src/offline_server/__main__.py` and `server.py`, and the comments in `server.toml`.

### Build its data and certificate

Also from `<repo>`. `cargo manager` is the Rust management program of `server/manager/`; since 2026-11-30 it replaces the old `hatch run server:offline-server serve|prepare|certs` (that hatch script now starts only the core server and needs `--config`). `bootstrap` (before: `prepare`) reads only local copies (the cache copies, captures and contributions named in `[prepare]` of `server.toml`) and writes what the server reads (`[content]`).

| What | Command |
|---|---|
| Everything the server reads | `cargo manager bootstrap`, then the Python command below for every step it reports as "not ported to Rust yet" |
| Only some steps, for example after a new capture | `cargo manager bootstrap battles` (steps: `webapp`, `web-files`, `quests`, `battles`, `training`, `gacha`, `filelist`; ported to Rust so far: `web-files`, `battles`, `filelist`) |
| A step that is not ported yet (`webapp`, `quests`, `training`, `gacha`) | `hatch run server:python -X utf8 -c "from offline_server import cli; cli.main()" prepare <step>` (the Python original; `hatch run server:offline-server prepare` no longer exists) |
| New data from the game's web cache | With the game closed, copy `AppData\LocalLow\dmm\ロススト\Vuplex.WebView\chromium-cache\Cache` to `local\work\web\webcache-raw\live-<date>\Cache`, then `cargo manager bootstrap` (and the Python command for the steps not ported yet) |
| Server certificate (once; reuses the CA) | `cargo manager certs` (for `app.lost-stories.net` and the `[server]` host) |

### Tests and code style

From `<repo>`:

| What | Command |
|---|---|
| Unit tests | `hatch run server:test` |
| Lint with fixes | `hatch check code --fix` |
| Format | `hatch check fmt --fix` |
| Only check, change nothing | `hatch check code`, `hatch check fmt` |
| Type check (strict) | `hatch run server:types` |

## A test session in the VM

In this order. Background: [Testing in a Hyper-V VM](../server/42-testing-in-a-vm.md).

| # | Where | Command |
|---|---|---|
| 1 | Host, admin | `Set-NetConnectionProfile -InterfaceAlias 'vEthernet (cgls-internal)' -NetworkCategory Private` (Windows resets it to Public, [Host firewall](../server/42-testing-in-a-vm.md#host-firewall)) |
| 2 | Host | Check: `Get-NetConnectionProfile -InterfaceAlias 'vEthernet (cgls-internal)'` must say `Private` |
| 3 | Host | Start the VM: `Start-VM 'CGLS Test VM'`, window: `vmconnect localhost 'CGLS Test VM'` (or Hyper-V Manager) |
| 4 | Host, project root | `cargo manager serve` |
| 5 | Host, project root | Only after changes: `cgls server vm scripts` (guest scripts), `cgls server vm bepinex` (plugin, game closed in the VM) |
| 6 | Guest | Desktop: `Start CGLS test.cmd` (runs `start-cgls.ps1`) |
| 7 | Host | Watch the server console and `server\data\game.log` |
| 8 | Guest | If something is wrong: `check-bepinex.ps1`, `show-log.ps1`, `check-net.ps1` (admin) |

Guest scripts run as `powershell -ExecutionPolicy Bypass -File C:\cgls-transfer\<script>`.

## Our CLI (`cgls`)

From `<repo>`. Full list: [Our CLI and scripts](../tooling/51-cli.md).

| What | Command |
|---|---|
| Run a command | `hatch run tools:cgls <group> <command>` (written `cgls <group> <command>` in this book) |
| Help | `hatch run tools:cgls --help`, `... <group> --help` |
| Set up or update its environment | `hatch env create tools` (downloads packages: ask first) |
| Push into the VM | `cgls server vm scripts`, `cgls server vm cert`, `cgls server vm bepinex`, `cgls server vm game [--repack]`, `cgls server vm gpu-driver` |
| Run a command | `cgls-tools\.venv\Scripts\cgls.exe <group> <command>` |
| Help | `cgls-tools\.venv\Scripts\cgls.exe --help`, `... <group> --help` |
| Set up or update its environment | `cd cgls-tools`, then `uv sync` (only with new dependencies: ask first) |
| Push into the VM | `cgls server vm push [--game]` (scripts, certificate, BepInEx and plugin; `--game` adds the game zips, `--gpu-driver` the NVIDIA driver), or one at a time: `cgls server vm scripts`, `cgls server vm cert`, `cgls server vm bepinex`, `cgls server vm game [--repack]`, `cgls server vm gpu-driver` |

## Our BepInEx plugin

| What | Command |
|---|---|
| Build | `dotnet build plugins\CglsRedirect -c Release` (gives `plugins\CglsRedirect\bin\CglsRedirect.dll`) |
| Into the VM | `cgls server vm bepinex` (game closed in the VM) |

Details: [BepInEx and our plugins](../tooling/53-bepinex.md).

## These notes

From `<repo>`:

| What | Command |
|---|---|
| Build the book | `mdbook build` (output in `local/book/`) |
| Live preview | `mdbook serve --open` |

## Needs your OK every time

A traffic capture contacts the real game server and records account data ([The web app](../server/36-web-app.md#captures-of-the-games-traffic)). Run it as admin from the project root:

```powershell
local\downloads\mitmproxy\.venv\Scripts\mitmweb.exe --mode "local:Vuplex WebView" --allow-hosts "app\.lost-stories\.net" --save-stream-file "local\work\captures\<name>.flows"
```

mitmproxy's CA is already trusted: it stays in your user store since 2026-11-15 (your decision).
