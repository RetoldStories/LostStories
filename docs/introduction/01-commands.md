# Commands

Created 2026-11-15. Audience: you. The commands used most, in one place. Each section links to the page with the details; when a command changes, update it there and here.

Shells: "admin" means a PowerShell started as administrator. Everything else runs in a normal PowerShell. "Guest" means inside the test VM.

## Run the offline server

From `<repo>\offline-server`:

```powershell
hatch run offline-server
```

Stop it with `Ctrl+C`. It reads `server.toml`. That file is set up for the test VM: it listens on `192.168.250.1:443` with HTTPS, using the certificate in `work/certs/`, and with the fixed user on. Logs go to the console, `data/server.log`, and on route B `data/game.log`.

| Variant | Command |
|---|---|
| Only on this PC, plain HTTP (quick check in a browser) | `hatch run offline-server --host 127.0.0.1 --port 8080 --http` |
| Other settings file | `hatch run offline-server --config other.toml` |
| Make the fixed account again from scratch | `hatch run offline-server --reset-fixed-user` |
| All options | `hatch run offline-server --help` |

`192.168.250.1` exists only while the VM's internal switch is up. If the server cannot bind to it, use `127.0.0.1`. Details: [Design and status](../../offline-server/docs/40-our-server.md), the docstring of `offline-server/src/offline_server/server.py`, and the comments in `server.toml`.

### Tests and code style

From `offline-server/`:

| What | Command |
|---|---|
| Unit tests | `hatch run python -m unittest discover tests` |
| Lint with fixes, then format | `hatch fmt` |
| Only check, change nothing | `hatch fmt --check` |

## A test session in the VM

In this order. Background: [Testing in a Hyper-V VM](../server/42-testing-in-a-vm.md).

| # | Where | Command |
|---|---|---|
| 1 | Host, admin | `Set-NetConnectionProfile -InterfaceAlias 'vEthernet (cgls-internal)' -NetworkCategory Private` (Windows resets it to Public, [Host firewall](../server/42-testing-in-a-vm.md#host-firewall)) |
| 2 | Host | Check: `Get-NetConnectionProfile -InterfaceAlias 'vEthernet (cgls-internal)'` must say `Private` |
| 3 | Host | Start the VM: `Start-VM 'CGLS Test VM'`, window: `vmconnect localhost 'CGLS Test VM'` (or Hyper-V Manager) |
| 4 | Host, `offline-server/` | `hatch run offline-server` |
| 5 | Host, project root | Only after changes: `cgls vm scripts` (guest scripts), `cgls vm bepinex` (plugin, game closed in the VM) |
| 6 | Guest | Desktop: `Start CGLS test.cmd` (runs `start-cgls.ps1`) |
| 7 | Host | Watch the server console and `offline-server\data\game.log` |
| 8 | Guest | If something is wrong: `check-bepinex.ps1`, `show-log.ps1`, `check-net.ps1 -NoHosts` (admin) |

Guest scripts run as `powershell -ExecutionPolicy Bypass -File C:\cgls-transfer\<script>`.

## Our CLI (`cgls`)

From `<repo>`. Full list: [Our CLI and scripts](../tooling/51-cli.md).

| What | Command |
|---|---|
| Run a command | `cgls-tools\.venv\Scripts\cgls.exe <group> <command>` |
| Help | `cgls-tools\.venv\Scripts\cgls.exe --help`, `... <group> --help` |
| Set up or update its environment | `cd cgls-tools`, then `uv sync` (only with new dependencies: ask first) |
| Server certificate (once; reuses the CA) | `cgls server certs --host app.lost-stories.net 192.168.250.1` |
| Training data for the server (after a new capture) | `cgls server training-data` |
| Gacha pools and rates for the server (after a rates capture) | `cgls server gacha-data` |
| Push into the VM | `cgls vm scripts`, `cgls vm cert`, `cgls vm bepinex`, `cgls vm game [--repack]`, `cgls vm gpu-driver` |

## Our BepInEx plugin

| What | Command |
|---|---|
| Build | `dotnet build plugins\CglsRedirect -c Release` (gives `plugins\CglsRedirect\bin\CglsRedirect.dll`) |
| Into the VM | `cgls vm bepinex` (game closed in the VM) |

Details: [BepInEx and our plugin](../tooling/53-our-bepinex-plugin.md).

## These notes

From `<repo>`:

| What | Command |
|---|---|
| Build the book | `mdbook build` (output in `book/`) |
| Live preview | `mdbook serve --open` |

## Needs your OK every time

These contact the real game server or record account data ([Web files and request log](../server/36-web-files-and-requests.md#capturing-the-games-traffic-2026-11-14)):

| What | Command |
|---|---|
| Trust mitmproxy's CA | Already done: it stays in your user store since 2026-11-15 (your decision), see [Web files and request log](../server/36-web-files-and-requests.md#capturing-the-games-traffic-2026-11-14) |
| Traffic capture (admin, project root) | `tools\mitmproxy\.venv\Scripts\mitmweb.exe --mode "local:Vuplex WebView" --allow-hosts "app\.lost-stories\.net" --save-stream-file "work\captures\<name>.flows"` |
