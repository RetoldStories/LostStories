"""Fixed locations of the game data and of this project's working folders.

The game folders are read-only for every command. Relative project paths are resolved against the
project root, which is the current folder unless CGLS_ROOT is set. The project's data lives outside
the repository, in the data folder next to it (layout: docs/tooling/54-data-folder.md).
"""
import os
from pathlib import Path

import collect_game_data as contrib_script

ROOT = Path(os.environ.get("CGLS_ROOT", ".")).resolve()
DATA_FOLDER = ROOT.parent / "data"
TOOLS = DATA_FOLDER / "downloads"
# The data folder by role: private input, what is built from it for the server, analysis output,
# the server's own files, and what is handed out.
SOURCES = DATA_FOLDER / "sources"
BUILD = DATA_FOLDER / "build"
RESEARCH = DATA_FOLDER / "research"
SERVER = DATA_FOLDER / "server"
OUTBOX = DATA_FOLDER / "outbox"

# From the game's files: the bundle index, the decompiled code, story, voices, textures, file lists.
GAME = RESEARCH / "game"
BUNDLES_TSV = GAME / "index" / "bundles.tsv"
SRC = GAME / "src"
STORY = GAME / "story"
VOICE = GAME / "voice"
BUNDLE_TEXTURES = GAME / "bundle-textures"
MANIFESTS = GAME / "manifests"
# Analysis tables made by the commands (endpoints, models, affectors, captions, ...).
TABLES = RESEARCH / "tables"
IMAGE_REVIEW = RESEARCH / "image-review"
# The web side: the web app and master lists, the web files of the game's cache, and fetched ones.
WEBAPP = BUILD / "webapp"
WEB_CACHE_FILES = BUILD / "web-files"
WEB_FETCHED = SOURCES / "fetched"
# What the offline server reads besides the web side, and its certificates.
GAME_DATA = BUILD / "game-data"
CERTS = SERVER / "certs"
# Contributors: what they sent (cgls contrib merge), each piece stored once, and the folder for them
# (cgls contrib pack).
CONTRIB_STORE = SOURCES / "contributions" / "store"
CONTRIB_PACKAGE = OUTBOX / "contrib-package"
VM_TRANSFER = OUTBOX / "vm" / "transfer"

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
