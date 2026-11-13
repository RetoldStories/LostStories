"""Push files into the Hyper-V test VM (docs/42-testing-in-a-vm.md).

Commands: cgls vm scripts | game | cert | bepinex | gpu-driver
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

from cgls.paths import BUNDLE_CACHE, INSTALL, LOCALLOW, WORK

HERE = Path(__file__).parent
GUEST = HERE / "guest"
TRANSFER = "C:\\cgls-transfer"
GAME = "C:\\Games\\codegeass"
DEFAULT_VM = "CGLS Test VM"
VM_TRANSFER = WORK / "vm-transfer"
# The three parts of the game copy (docs/42, step 3). Not copied: the web
# view's browser profile with the account's cookies, crash reports, analytics, logs.
PARTS = {
    "install.zip": (INSTALL, ["."], ["debug.log"], 257),
    "dmm-locallow.zip": (LOCALLOW, ["raw_data", "com.unity.addressables", "asset-bundle"], [], 8783),
    "unity-cache.zip": (BUNDLE_CACHE, ["."], [], 68621),
}


def powershell(*args, capture=False):
    return subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", *args],
                          capture_output=capture, text=capture, check=False)


def copy(vm, pairs):
    """Copy (host path, guest path) pairs into the VM in one PowerShell run."""
    pairs = [(Path(src), dst) for src, dst in pairs]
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


def tree(root, guest_root):
    """Every file below root, mapped to the same relative path below guest_root."""
    root = Path(root)
    return [(f, guest_root + "\\" + str(f.relative_to(root))) for f in sorted(root.rglob("*")) if f.is_file()]


def scripts(vm, guest_user):
    """The guest scripts, the start script and a desktop launcher for it."""
    pairs = [(GUEST / name, f"{TRANSFER}\\{name}")
             for name in ("unpack.ps1", "check-net.ps1", "show-log.ps1", "install-gpu-driver.ps1")]
    pairs.append((GUEST / "start-cgls.ps1", "C:\\Games\\start-cgls.ps1"))
    with tempfile.TemporaryDirectory() as tmp:
        launcher = Path(tmp) / "start.cmd"
        launcher.write_text("@echo off\r\nrem Starts the CGLS test copy. Only use it once our server is reachable.\r\n"
                            "powershell -NoProfile -ExecutionPolicy Bypass -File C:\\Games\\start-cgls.ps1\r\n",
                            encoding="ascii")
        pairs.append((launcher, f"C:\\Users\\{guest_user}\\Desktop\\Start CGLS test.cmd"))
        copy(vm, pairs)
    print(f"Guest: run scripts from {TRANSFER}, start the game with 'Start CGLS test.cmd' on the desktop.")


def pack(out, repack):
    """Pack the three parts as uncompressed zips (needs 7z on PATH)."""
    out = Path(out)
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


def game(vm, out, repack):
    """Pack the game copy (if needed) and copy the zips into the VM."""
    pack(out, repack)
    copy(vm, [(Path(out) / name, f"{TRANSFER}\\{name}") for name in PARTS])
    print(f"Guest: powershell -ExecutionPolicy Bypass -File {TRANSFER}\\unpack.ps1 (as the playing user).")


def cert(vm, ca):
    copy(vm, [(ca, f"{TRANSFER}\\cgls-ca.crt")])
    print("Guest (admin): Import-Certificate -FilePath C:\\cgls-transfer\\cgls-ca.crt "
          "-CertStoreLocation Cert:\\LocalMachine\\Root")


def bepinex(vm, bepinex_dir, plugin):
    """BepInEx and the redirect plugin into the guest's game copy (never this PC's install)."""
    bepinex_dir = Path(bepinex_dir)
    if not (bepinex_dir / "winhttp.dll").is_file():
        raise SystemExit(f"BepInEx not found in {bepinex_dir}")
    pairs = tree(bepinex_dir, GAME)
    pairs.append((plugin, f"{GAME}\\BepInEx\\plugins\\{Path(plugin).name}"))
    copy(vm, pairs)
    print(f"Guest: BepInEx log in {GAME}\\BepInEx\\LogOutput.log; "
          f"to switch it off set enabled = false in {GAME}\\doorstop_config.ini.")


def gpu_driver(vm):
    """Stage this PC's NVIDIA driver in the guest for GPU partitioning."""
    done = powershell("-Command", "(Get-CimInstance Win32_VideoController | Where-Object Name -like '*NVIDIA*' "
                      "| Select-Object -First 1).InstalledDisplayDrivers", capture=True)
    first = done.stdout.strip().split(",")[0]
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

