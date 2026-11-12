"""Fixed locations of the game data and of this project's working folders.

The game folders are read-only for every command. Relative project paths are resolved against the
project root, which is the current folder unless CGLS_ROOT is set.
"""
import os
from pathlib import Path

ROOT = Path(os.environ.get("CGLS_ROOT", ".")).resolve()
WORK = ROOT / "work"
TOOLS = ROOT / "tools"

INSTALL = Path(r"D:\Games\codegeass")
DATA = INSTALL / "ロススト_Data"
LOCALLOW = Path.home() / "AppData" / "LocalLow" / "dmm" / "ロススト"
CATALOG_DIR = LOCALLOW / "com.unity.addressables"
RAW_DATA = LOCALLOW / "raw_data"
WEBVIEW_CACHE = LOCALLOW / "Vuplex.WebView" / "chromium-cache" / "Cache"
BUNDLE_CACHE = Path.home() / "AppData" / "LocalLow" / "Unity" / "dmm_ロススト"

GAME_ROOTS = {
    "codegeass": INSTALL,
    "ロススト": LOCALLOW,
    "dmm_ロススト": BUNDLE_CACHE,
}

VGMSTREAM = TOOLS / "vgmstream-win64" / "vgmstream-cli.exe"
