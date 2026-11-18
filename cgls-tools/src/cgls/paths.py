"""Fixed locations of the game data and of this project's working folders.

The game folders are read-only for every command. Relative project paths are resolved against the
project root, which is the current folder unless CGLS_ROOT is set.
"""
import os
from pathlib import Path

from cgls.contrib import collect_game_data as contrib_script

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
# Copies of the web view's Cache folder (private), one folder each with a Cache inside.
WEBCACHE_COPIES = WORK / "webcache-raw"
# What contributors sent (cgls contrib merge), each piece stored once.
CONTRIB_STORE = WORK / "contributions" / "store"
CONTRIB_QUESTS = CONTRIB_STORE / "quests"
# Recordings contributors sent, read like our own captures.
CONTRIB_CAPTURES = CONTRIB_STORE / "captures"

# The game's install folder: CGLS_GAME, else where the game's settings have it (dmmgame.cnf), the
# same lookup the contributor script uses.
INSTALL = Path(os.environ["CGLS_GAME"]) if os.environ.get("CGLS_GAME") else contrib_script.find_game() or Path("codegeass-not-found")
# The three game folders by area name, as the contributor script and the manifest see them.
GAME_ROOTS = contrib_script.default_roots(INSTALL)
DATA = INSTALL / "ロススト_Data"
LOCALLOW = GAME_ROOTS[contrib_script.DOWNLOADS]
CATALOG_DIR = LOCALLOW / "com.unity.addressables"
RAW_DATA = LOCALLOW / "raw_data"
WEBVIEW_CACHE = LOCALLOW.joinpath(*contrib_script.WEB_CACHE)
BUNDLE_CACHE = GAME_ROOTS[contrib_script.BUNDLES]

VGMSTREAM = TOOLS / "vgmstream-win64" / "vgmstream-cli.exe"
