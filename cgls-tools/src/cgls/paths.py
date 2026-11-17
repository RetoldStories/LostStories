"""Fixed locations of the game data and of this project's working folders.

The game folders are read-only for every command. Relative project paths are resolved against the
project root, which is the current folder unless CGLS_ROOT is set.
"""
import os
from pathlib import Path

from cgls.contrib.game_data.collect_game_data import find_game

ROOT = Path(os.environ.get("CGLS_ROOT", ".")).resolve()
WORK = ROOT / "work"
TOOLS = ROOT / "tools"
# Tables and data made by the commands, the bundle index, the decompiled code.
OFFLINE = WORK / "offline"
BUNDLES_TSV = WORK / "index" / "bundles.tsv"
SRC = WORK / "src"
STORY = WORK / "story"
WEBAPP = WORK / "webapp"
CAPTURES = WORK / "captures"
# Recordings contributors sent (cgls contrib merge), read like our own captures.
CONTRIB_CAPTURES = WORK / "contributions" / "store" / "captures"

# The game's install folder: CGLS_GAME, else where the game's settings have it (dmmgame.cnf), the
# same lookup the contributor script uses.
INSTALL = Path(os.environ["CGLS_GAME"]) if os.environ.get("CGLS_GAME") else find_game() or Path("codegeass-not-found")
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
