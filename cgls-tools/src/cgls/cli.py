"""The `cgls` command: every analysis tool of this project behind one CLI.

The groups follow the sections of the project's book (docs/): the game, translation, the server
(with its test VM), contributors, the backup. Run it from the project root (<repo>) or set
CGLS_ROOT; CGLS_GAME overrides the game folder found through the DMM Game Player. Defaults point
at the usual places under work/. Every command only reads the game folders; outputs go to work/
or backup/.
"""
import io
import sys
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

from cyclopts import App, Parameter

from cgls.paths import BUNDLES_TSV, CAPTURES, CONTRIB_CAPTURES, OFFLINE, RAW_DATA, ROOT, SRC, STORY, TOOLS, WEBAPP, WORK

app = App(name="cgls", help="Analysis tools for Code Geass: Lost Stories.", version=version("cgls-tools"))
game = app.command(App(name="game", help="The installed game: catalogs, bundles, files and tables from its code."))
translation = app.command(App(name="translation", help="Story text, story commands, captions, text in images, voices."))
server = app.command(App(name="server", help="Our offline server: the data it reads, its certificates, the game's web app."))
vm = server.command(App(name="vm", help="Push files into the Hyper-V test VM (needs it running)."))
contrib = app.command(App(name="contrib", help="Contributors: the folder for them, our lists, merging what they send."))
backup = app.command(App(name="backup", help="Compare the game folders with the backup and pack supplements."))

VM_NAME = "CGLS Test VM"


# game -------------------------------------------------------------------------------------------

@game.command(name="catalog-index")
def game_catalog_index(out: Path = BUNDLES_TSV) -> None:
    """Map every catalog bundle to its file in the Unity cache."""
    from cgls.game import catalog
    catalog.main(out)


@game.command(name="textassets")
def game_textassets(out: Path, bundle: Annotated[list[Path], Parameter(consume_multiple=True)]) -> None:
    """Write every TextAsset of the given bundle files to OUT (for example the prologue battles)."""
    from cgls.game import textassets
    textassets.main(out, *bundle)


@game.command(name="filelist")
def game_filelist(raw_data: Path = RAW_DATA, out: Path = OFFLINE / "filelist.json") -> None:
    """Rebuild the game's local file list from the .info files in raw_data."""
    from cgls.game import filelist
    filelist.main(raw_data, out)


@game.command(name="affectors")
def game_affectors(src: Path = SRC, out: Path = OFFLINE) -> None:
    """Build the affector code table and the parameter positions of every affector class (decompiled code)."""
    from cgls.game import affector_positions, affector_table
    affector_table.main(src, out / "affector_codes.tsv")
    affector_positions.main(src, out)


@game.command(name="battle-ui")
def game_battle_ui(src: Path = SRC, out: Path = OFFLINE / "battle_ui_classes.tsv") -> None:
    """List the battle UI and Timeline classes (decompiled code)."""
    from cgls.game import battle_ui
    battle_ui.main(src, out)


@game.command(name="strings")
def game_strings(src: Path = SRC, out: Path = OFFLINE / "code_japanese_strings.tsv") -> None:
    """List Japanese string literals in the game code that a player may see (decompiled code)."""
    from cgls.game import strings
    strings.main(src, out)


# translation ------------------------------------------------------------------------------------

@translation.command(name="story-json")
def translation_story_json(bundles: Path = BUNDLES_TSV, work: Path = STORY, filter: str = "") -> None:
    """Copy the JSON bundles (story, voice lines) and extract their TextAssets.

    Parameters
    ----------
    filter
        Only bundles whose id contains this text.
    """
    from cgls.translation import story_json
    story_json.main(bundles, work, filter)


@translation.command(name="export")
def translation_export(json_dir: Path = STORY / "json", out: Path = STORY / "lines.tsv") -> None:
    """Export every story line (text, speaker, place) to one table."""
    from cgls.translation import export
    export.main(json_dir, out)


@translation.command(name="fields")
def translation_fields(json_dir: Path = STORY / "json", out: Path = OFFLINE / "story_command_fields.tsv") -> None:
    """Count the story command types and their fields."""
    from cgls.translation import fields
    fields.main(json_dir, out)


@translation.command(name="timeline")
def translation_timeline(bundles: Path = BUNDLES_TSV, out_dir: Path = OFFLINE) -> None:
    """Survey Timeline tracks and caption lines in the prefab bundles."""
    from cgls.translation import timeline
    timeline.main(bundles, out_dir)


@translation.command(name="caption-match")
def translation_caption_match(captions: Path = OFFLINE / "timeline_captions.tsv", lines: Path = STORY / "lines.tsv",
                              out: Path = OFFLINE / "caption_story_match.tsv") -> None:
    """Check which movie caption lines also appear in the story JSON."""
    from cgls.translation import caption_match
    caption_match.main(captions, lines, out)


@translation.command(name="image-sheets")
def translation_image_sheets(out: Path = WORK / "image-review",
                             group: Annotated[list[str] | None, Parameter(consume_multiple=True)] = None) -> None:
    """Draw contact sheets of the web images, per folder group (text in images)."""
    from cgls.translation import image_sheets
    image_sheets.main(out, group or [])


@translation.command(name="textures")
def translation_textures(spec: Annotated[list[str], Parameter(consume_multiple=True)],
                         out: Path = WORK / "bundle-textures") -> None:
    """List textures and draw contact sheets for bundle groups (`<prefix>[:<sample>]` or `install`)."""
    from cgls.translation import textures
    textures.main(out, spec)


@translation.command(name="voice")
def translation_voice(sound: Path, out: Path = WORK / "voice", jobs: int = 4) -> None:
    """Decode the CRI voice banks to FLAC (copies each bank first, resumable). Needs vgmstream and ffmpeg."""
    from cgls.translation import voice
    voice.main(sound, out, jobs)


# server -----------------------------------------------------------------------------------------

@server.command(name="certs")
def server_certs(out: Path = WORK / "certs",
                 host: Annotated[list[str], Parameter(consume_multiple=True)] = ["app.lost-stories.net"]) -> None:
    """Make a local CA (reused if present) and a TLS certificate for our server.

    Parameters
    ----------
    host
        Host names the certificate is valid for. The first one is also its common name.
    """
    from cgls.server import certs
    certs.main(out, host)


@server.command(name="webapp")
def server_webapp(work: Path = WEBAPP) -> None:
    """Extract the web app and the game data lists from the live web cache (copies it first). Private output."""
    from cgls.server import webapp
    webapp.main(work)


@server.command(name="web-files")
def server_web_files(cache: Path, out: Path, label: str) -> None:
    """Extract every /web/ file from a copy of a Chromium cache folder."""
    from cgls.server import web_files
    web_files.main(cache, out, label)


@server.command(name="quests")
def server_quests(out: Path = OFFLINE / "quests", cache: Annotated[list[Path] | None, Parameter(consume_multiple=True)] = None,
                  captures: Annotated[list[Path] | None, Parameter(consume_multiple=True)] = None) -> None:
    """Collect quest and chapter objects from cached server answers, captures and contributions, without account fields.

    Parameters
    ----------
    cache
        Copies of the Chromium Cache folder. Default: every work/webcache-raw/*/Cache.
    captures
        Folders of split captures (*.response.json). Default: every folder in work/captures and the
        contributed recordings.
    """
    from cgls.server import quests
    folders = cache or sorted((WORK / "webcache-raw").glob("*/Cache"))
    split = captures or sorted(p for root in (CAPTURES, CONTRIB_CAPTURES) for p in root.glob("*") if p.is_dir())
    store = WORK / "contributions" / "store" / "quests"
    quests.main(out, *folders, captures=tuple(split), contributed=store if store.is_dir() else None)


@server.command(name="training")
def server_training(captures: Annotated[list[Path], Parameter(consume_multiple=True)] = [CAPTURES, CONTRIB_CAPTURES],
                    card_util: Path = WEBAPP / "app" / "web" / "js" / "util" / "CardUtil.js",
                    out: Path = OFFLINE / "training.json") -> None:
    """Collect the training rooms from captured answers and the card tables from the client.

    Parameters
    ----------
    captures
        Folders searched for *.response.json files (split captures; private, only room objects are kept).
    card_util
        The web app's CardUtil.js (exp and growth tables).
    """
    from cgls.server import training
    training.main(captures, card_util, out)


@server.command(name="gacha")
def server_gacha(captures: Annotated[list[Path], Parameter(consume_multiple=True)] = [CAPTURES, CONTRIB_CAPTURES],
                 out: Path = OFFLINE / "gacha.json") -> None:
    """Collect gacha pools and rates from captured rates popups (gacha/probability).

    Parameters
    ----------
    captures
        Folders searched for split gacha/probability answers (private; only card ids and rates are kept).
    """
    from cgls.server import gacha
    gacha.main(captures, out)


@server.command(name="endpoints")
def server_endpoints(js: Path, out: Path = OFFLINE) -> None:
    """Read endpoints, page models and native commands from one merged web app JS folder."""
    from cgls.server import endpoints
    endpoints.main(js, out)


@server.command(name="events")
def server_events(quests_json: Path = OFFLINE / "quests" / "quests.json", master: Path = WEBAPP / "master",
                  bundles: Path = BUNDLES_TSV, out: Path = OFFLINE) -> None:
    """Map expedition quest ids to story events and list each event's battle map group."""
    from cgls.server import events
    events.main(quests_json, master, bundles, out)


# server vm --------------------------------------------------------------------------------------

@vm.command(name="scripts")
def vm_scripts(name: str = VM_NAME, guest_user: str = "Test") -> None:
    """Copy every guest PowerShell script to C:\\cgls-transfer, plus a desktop launcher for the game.

    Parameters
    ----------
    name
        Hyper-V name of the VM.
    guest_user
        Windows user in the VM whose desktop gets the launcher.
    """
    from cgls.server.vm import push
    push.scripts(name, guest_user)


@vm.command(name="game")
def vm_game(name: str = VM_NAME, out: Path = WORK / "vm-transfer", repack: bool = False) -> None:
    """Pack the game copy as three zips (reused if present) and copy them into the VM.

    Parameters
    ----------
    repack
        Pack again even if the zips exist (after a game update).
    """
    from cgls.server.vm import push
    push.game(name, out, repack)


@vm.command(name="cert")
def vm_cert(name: str = VM_NAME, ca: Path = WORK / "certs" / "cgls-ca.crt") -> None:
    """Copy our CA certificate into the VM (import it there as admin)."""
    from cgls.server.vm import push
    push.cert(name, ca)


@vm.command(name="bepinex")
def vm_bepinex(name: str = VM_NAME, bepinex: Path = TOOLS / "BepInEx",
               plugin: Path = ROOT / "plugins" / "CglsRedirect" / "bin" / "CglsRedirect.dll",
               corlib: Path = TOOLS / "corlib-2021.3", no_corlib: bool = False) -> None:
    """Copy BepInEx, the redirect plugin and a complete mscorlib into the VM's game copy (never this PC's install).

    Parameters
    ----------
    corlib
        Folder with a complete mscorlib.dll of Unity 2021.3; the game's own is stripped.
    no_corlib
        Leave the corlib out and clear Doorstop's dll_search_path_override.
    """
    from cgls.server.vm import push
    push.bepinex(name, bepinex, plugin, None if no_corlib else corlib)


@vm.command(name="gpu-driver")
def vm_gpu_driver(name: str = VM_NAME) -> None:
    """Stage this PC's NVIDIA driver in the VM for GPU partitioning."""
    from cgls.server.vm import push
    push.gpu_driver(name)


# contrib ----------------------------------------------------------------------------------------

@contrib.command(name="pack")
def contrib_pack(out: Path = WORK / "contrib") -> None:
    """Write the contributor folder, ready to zip: the script, its README and the lists of what we have."""
    from cgls.contrib import contributions
    contributions.pack(out)


@contrib.command(name="manifest")
def contrib_manifest(out: Path | None = None) -> None:
    """Write path, size and SHA-256 of every game content file, the contributor script's game file list."""
    import datetime

    from cgls.contrib import manifest
    manifest.main(out or WORK / f"game-manifest-{datetime.date.today().isoformat()}.tsv.gz")


@contrib.command(name="merge")
def contrib_merge(zips: list[Path]) -> None:
    """Store contributors' send-me.zip files (deduplicated) and apply them for the offline server."""
    from cgls.contrib import contributions
    contributions.merge(zips)


@contrib.command(name="apply")
def contrib_apply() -> None:
    """Apply the stored contributions again (after cgls server webapp or cgls server quests)."""
    from cgls.contrib import contributions
    contributions.apply()


# backup -----------------------------------------------------------------------------------------

@backup.command(name="compare")
def backup_compare(listing: Path, out: Path) -> None:
    """Compare the three game folders with a `7z l -slt` listing of the full backup (size, CRC32)."""
    from cgls.backup import compare
    compare.main(listing, out)


@backup.command(name="supplement")
def backup_supplement(diff: Path, out: Path) -> None:
    """Pack the added and changed files of a comparison into a supplement archive (needs 7z)."""
    from cgls.backup import supplement
    supplement.main(diff, out)


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    app()
