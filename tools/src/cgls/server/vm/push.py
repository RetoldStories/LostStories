"""Push files into the Hyper-V test VM (docs/server/42-testing-in-a-vm.md).

Commands: cgls server vm push | scripts | game | cert | bepinex | gpu-driver
Every command copies from this PC into the running VM with Copy-VMFile (through
host/copy-files.ps1) and only reads the game folders. Copy-VMFile cannot write
into the guest's system folders, so files bound there are staged in
C:\\cgls-transfer and moved by a guest script. The guest scripts live in
guest/: plain ASCII, the Japanese folder name is built from character codes.
"""
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

# (file on this PC, path in the guest)
type Pair = tuple[Path, str]

from cgls.paths import BUNDLE_CACHE, INSTALL, LOCALLOW

HERE = Path(__file__).parent
GUEST = HERE / "guest"
TRANSFER = "C:\\cgls-transfer"
GAME = "C:\\Games\\codegeass"
DEFAULT_VM = "CGLS Test VM"
# The three parts of the game copy (docs/42, step 3). Not copied: the web
# view's browser profile with the account's cookies, crash reports, analytics, logs.
# zip name: (folder, items to pack, excluded names, expected file count)
PARTS: dict[str, tuple[Path, list[str], list[str], int]] = {
    "install.zip": (INSTALL, ["."], ["debug.log"], 257),
    "dmm-locallow.zip": (LOCALLOW, ["raw_data", "com.unity.addressables", "asset-bundle"], [], 8783),
    "unity-cache.zip": (BUNDLE_CACHE, ["."], [], 68621),
}


def powershell(*args: str, capture: bool = False) -> subprocess.CompletedProcess[Any]:
    return subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", *args],
                          capture_output=capture, text=capture, check=False)


def copy(vm: str, pairs: list[Pair]) -> None:
    """Copy (host path, guest path) pairs into the VM in one PowerShell run."""
    missing = [str(src) for src, _ in pairs if not src.is_file()]
    if missing:
        raise SystemExit("missing on this PC:\n  " + "\n  ".join(missing))
    with tempfile.TemporaryDirectory() as tmp:
        listing = Path(tmp) / "files.json"
        # ASCII JSON: Japanese names travel as \u escapes, whatever the console encoding.
        listing.write_text(json.dumps([{"src": str(s), "dst": d} for s, d in pairs]), encoding="utf-8")
        done = powershell("-File", str(HERE / "host" / "copy-files.ps1"), "-VMName", vm, "-List", str(listing))
    if done.returncode:
        raise SystemExit(done.returncode)


def tree(root: Path, guest_root: str) -> list[Pair]:
    """Every file below root, mapped to the same relative path below guest_root."""
    return [(f, guest_root + "\\" + str(f.relative_to(root))) for f in sorted(root.rglob("*")) if f.is_file()]


def scripts(vm: str, guest_user: str) -> None:
    """Every guest script (guest/*.ps1) to C:\\cgls-transfer, and a desktop launcher for start-cgls.ps1."""
    found = sorted(GUEST.glob("*.ps1"))
    pairs = [(f, f"{TRANSFER}\\{f.name}") for f in found]
    with tempfile.TemporaryDirectory() as tmp:
        launcher = Path(tmp) / "start.cmd"
        launcher.write_text("@echo off\r\nrem Starts the CGLS test copy. Only use it once our server is reachable.\r\n"
                            f"powershell -NoProfile -ExecutionPolicy Bypass -File {TRANSFER}\\start-cgls.ps1\r\n",
                            encoding="ascii")
        pairs.append((launcher, f"C:\\Users\\{guest_user}\\Desktop\\Start CGLS test.cmd"))
        copy(vm, pairs)
    print(f"Copied {len(found)} scripts: {', '.join(f.name for f in found)}")
    print(f"Guest: run them from {TRANSFER}, start the game with 'Start CGLS test.cmd' on the desktop.")


def pack(out: Path, repack: bool) -> None:
    """Pack the three parts as uncompressed zips (needs 7z on PATH)."""
    out.mkdir(parents=True, exist_ok=True)
    for name, (root, items, excludes, files) in PARTS.items():
        target = out / name
        if target.is_file() and not repack:
            print(f"{name}: exists, reused ({files} files expected)")
            continue
        target.unlink(missing_ok=True)
        print(f"{name}: packing {root} ...")
        args = ["7z", "a", "-tzip", "-mx=0", "-bso0", "-bsp0", str(target), *items]
        args += [f"-x!{x}" for x in excludes]
        subprocess.run(args, cwd=root, check=True)


def game(vm: str, out: Path, repack: bool) -> None:
    """Pack the game copy (if needed) and copy the zips into the VM."""
    pack(out, repack)
    copy(vm, [(out / name, f"{TRANSFER}\\{name}") for name in PARTS])
    print(f"Guest: powershell -ExecutionPolicy Bypass -File {TRANSFER}\\unpack.ps1 (as the playing user).")


def cert(vm: str, ca: Path) -> None:
    copy(vm, [(ca, f"{TRANSFER}\\cgls-ca.crt")])
    print("Guest (admin): Import-Certificate -FilePath C:\\cgls-transfer\\cgls-ca.crt "
          "-CertStoreLocation Cert:\\LocalMachine\\Root")


def doorstop_config(text: str, search_path: str) -> str:
    """doorstop_config.ini with dll_search_path_override set (empty: unset)."""
    lines = [f"dll_search_path_override = {search_path}" if line.strip().startswith("dll_search_path_override") else line
             for line in text.splitlines()]
    return "\r\n".join(lines) + "\r\n"


def bepinex(vm: str, bepinex_dir: Path, plugin: Path, corlib: Path | None) -> None:
    """BepInEx, the redirect plugin and a complete corlib into the guest's game copy (never this PC's install).

    The game's mscorlib is stripped (BepInEx's preloader needs functions it lacks), so the
    corlib folder goes to BepInEx\\corlib and Doorstop searches it before the game's Managed.
    """
    if not (bepinex_dir / "winhttp.dll").is_file():
        raise SystemExit(f"BepInEx not found in {bepinex_dir}")
    pairs = [(src, dst) for src, dst in tree(bepinex_dir, GAME) if src.name != "doorstop_config.ini"]
    pairs.append((plugin, f"{GAME}\\BepInEx\\plugins\\{plugin.name}"))
    search_path = ""
    if corlib:
        if not (corlib / "mscorlib.dll").is_file():
            raise SystemExit(f"no mscorlib.dll in {corlib} (see docs/server/42-testing-in-a-vm.md)")
        pairs += [(f, f"{GAME}\\BepInEx\\corlib\\{f.name}") for f in sorted(corlib.glob("*.dll"))]
        search_path = "BepInEx\\corlib"
    with tempfile.TemporaryDirectory() as tmp:
        ini = Path(tmp) / "doorstop_config.ini"
        ini.write_text(doorstop_config((bepinex_dir / "doorstop_config.ini").read_text(encoding="utf-8"), search_path),
                       encoding="utf-8", newline="")
        pairs.append((ini, f"{GAME}\\doorstop_config.ini"))
        copy(vm, pairs)
    print(f"dll_search_path_override = {search_path or '(empty)'}")
    print(f"Guest: BepInEx log in {GAME}\\BepInEx\\LogOutput.log; "
          f"to switch it off set enabled = false in {GAME}\\doorstop_config.ini.")


def everything(vm: str, guest_user: str, ca: Path, bepinex_dir: Path, plugin: Path, corlib: Path | None,
               with_game: bool, out: Path, repack: bool, with_gpu_driver: bool) -> None:
    """scripts, cert and bepinex, optionally the game zips and the GPU driver, in one go.

    Everything is checked before the first copy, so a missing file stops it early.
    """
    needed = [ca, plugin, bepinex_dir / "winhttp.dll"] + ([corlib / "mscorlib.dll"] if corlib else [])
    missing = [str(f) for f in needed if not f.is_file()]
    if missing:
        raise SystemExit("missing on this PC (plugin: dotnet build plugins\\CglsRedirect -c Release):\n  "
                         + "\n  ".join(missing))
    scripts(vm, guest_user)
    cert(vm, ca)
    bepinex(vm, bepinex_dir, plugin, corlib)
    if with_game:
        game(vm, out, repack)
    if with_gpu_driver:
        gpu_driver(vm)
    print("Guest, in this order:")
    steps = ["(admin) Import-Certificate -FilePath C:\\cgls-transfer\\cgls-ca.crt -CertStoreLocation Cert:\\LocalMachine\\Root"]
    if with_gpu_driver:
        steps.append("(admin) powershell -ExecutionPolicy Bypass -File C:\\cgls-transfer\\install-gpu-driver.ps1, then restart the VM")
    if with_game:
        steps.append("(playing user) powershell -ExecutionPolicy Bypass -File C:\\cgls-transfer\\unpack.ps1")
    steps += ["(admin) check-net.ps1", "check-bepinex.ps1 after the first game start"]
    for number, step in enumerate(steps, 1):
        print(f"  {number}. {step}")


def gpu_driver(vm: str) -> None:
    """Stage this PC's NVIDIA driver in the guest for GPU partitioning."""
    done = powershell("-Command", "(Get-CimInstance Win32_VideoController | Where-Object Name -like '*NVIDIA*' "
                      "| Select-Object -First 1).InstalledDisplayDrivers", capture=True)
    output: str = done.stdout
    first = output.strip().split(",")[0]
    if not first:
        raise SystemExit("no NVIDIA driver found on this PC")
    repo = Path(first).parent
    stage = f"{TRANSFER}\\gpu-driver"
    pairs = tree(repo, f"{stage}\\HostDriverStore\\FileRepository\\{repo.name}")
    for folder in (Path("C:/Windows/System32"), Path("C:/Windows/SysWOW64")):
        pairs += [(f, f"{stage}\\{folder.name}\\{f.name}") for f in sorted(folder.glob("nv*")) if f.is_file()]
    print(f"driver folder {repo} ({len(pairs)} files with the nv* files)")
    copy(vm, pairs)
    print(f"Guest (admin): powershell -ExecutionPolicy Bypass -File {TRANSFER}\\install-gpu-driver.ps1, "
          "then restart the VM. Repeat after every NVIDIA driver update on this PC.")

