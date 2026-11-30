"""Fixed locations of the game data and of this project's working folders.

The game folders are read-only for every command. Relative project paths are resolved against the
project root, which is the current folder unless CGLS_ROOT is set.
"""
import os
from pathlib import Path

from cgls.contrib import collect_game_data as contrib_script

ROOT = Path(os.environ.get("CGLS_ROOT", ".")).resolve()
WORK = ROOT / "work"
TOOLS = ROOT / "local" / "downloads"
# The layout of work/ (docs/tooling/54-work-folder.md): what comes from the game's files, from its
# web side, what the server reads, plus captures, contributions, updates, the VM and scratch.
GAME = WORK / "game"
WEB = WORK / "web"
SERVER = WORK / "server"
CAPTURES = WORK / "captures"
CONTRIBUTIONS = WORK / "contributions"
UPDATES = WORK / "updates"
VM = WORK / "vm"
SCRATCH = WORK / "scratch"

# From the game's files: the bundle index, the decompiled code, story, voices, textures, file lists.
BUNDLES_TSV = GAME / "index" / "bundles.tsv"
SRC = GAME / "src"
STORY = GAME / "story"
VOICE = GAME / "voice"
BUNDLE_TEXTURES = GAME / "bundle-textures"
MANIFESTS = GAME / "manifests"
# The web side: the web app and master lists, the web files of the game's cache and fetched ones.
WEBAPP = WEB / "webapp"
WEB_CACHE_FILES = WEB / "cache-web"
WEB_FETCHED = WEB / "fetched"
# What the offline server reads: tables and data made by the commands, its certificates.
OFFLINE = SERVER / "offline"
CERTS = SERVER / "certs"
# Contributors: the folder for them (cgls contrib pack) and what they sent (cgls contrib merge),
# each piece stored once.
CONTRIB_PACKAGE = CONTRIBUTIONS / "package"
CONTRIB_STORE = CONTRIBUTIONS / "store"
VM_TRANSFER = VM / "transfer"
IMAGE_REVIEW = SCRATCH / "image-review"

# The game's install folder: CGLS_GAME, else where the game's settings have it (dmmgame.cnf), the
# same lookup the contributor script uses.
INSTALL = Path(os.environ["CGLS_GAME"]) if os.environ.get("CGLS_GAME") else contrib_script.find_game() or Path("codegeass-not-found")
# The three game folders by area name, as the contributor script and the manifest see them.
GAME_ROOTS = contrib_script.default_roots(INSTALL)
DATA = INSTALL / "ロススト_Data"
LOCALLOW = GAME_ROOTS[contrib_script.DOWNLOADS]
CATALOG_DIR = LOCALLOW / "com.unity.addressables"
BUNDLE_CACHE = GAME_ROOTS[contrib_script.BUNDLES]

VGMSTREAM = TOOLS / "vgmstream-win64" / "vgmstream-cli.exe"
