"""The `cgls` command: every analysis tool of this project behind one CLI.

Run it from the project root (<repo>) or set CGLS_ROOT. Defaults point at the usual places
under work/. Every command only reads the game folders; outputs go to work/ or backup/.
"""
import io
import sys
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

from cyclopts import App, Parameter

from cgls.paths import RAW_DATA, ROOT, TOOLS, WORK

app = App(name="cgls", help="Analysis tools for Code Geass: Lost Stories.", version=version("cgls-tools"))
game = app.command(App(name="game", help="Catalogs, bundles and files of the installed game."))
backup = app.command(App(name="backup", help="Compare the game folders with the backup and pack supplements."))
story = app.command(App(name="story", help="Story text, story commands and movie captions."))
web = app.command(App(name="web", help="The web view cache: web app files, server answers, images."))
quests = app.command(App(name="quests", help="Quest definitions and event tables from cached server answers."))
code = app.command(App(name="code", help="Tables read from the decompiled game code in work/src."))
media = app.command(App(name="media", help="Voices and textures."))
server = app.command(App(name="server", help="Helpers for running our offline server."))
vm = app.command(App(name="vm", help="Push files into the Hyper-V test VM (needs it running)."))
contrib = app.command(App(name="contrib", help="The contributor folder and merging what contributors send."))

OFFLINE = WORK / "offline"
BUNDLES_TSV = WORK / "index" / "bundles.tsv"
SRC = WORK / "src"


# game -------------------------------------------------------------------------------------------

@game.command(name="catalog-index")
def catalog_index(out: Path = BUNDLES_TSV) -> None:
    """Map every catalog bundle to its file in the Unity cache."""
    from cgls.game import catalog
    catalog.main(out)


@game.command(name="extract-json")
def extract_json(bundles: Path = BUNDLES_TSV, work: Path = WORK / "story", filter: str = "") -> None:
    """Copy the JSON bundles (story, voice lines) and extract their TextAssets.

    Parameters
    ----------
    filter
        Only bundles whose id contains this text.
    """
    from cgls.game import bundles as module
    module.main(bundles, work, filter)


@game.command(name="textassets")
def textassets(out: Path, bundle: Annotated[list[Path], Parameter(consume_multiple=True)]) -> None:
    """Write every TextAsset of the given bundle files to OUT (for example the prologue battles)."""
    from cgls.game import textassets as module
    module.main(out, *bundle)


@game.command(name="filelist")
def filelist(raw_data: Path = RAW_DATA, out: Path = OFFLINE / "filelist.json") -> None:
    """Rebuild the game's local file list from the .info files in raw_data."""
    from cgls.game import filelist as module
    module.main(raw_data, out)


# backup -----------------------------------------------------------------------------------------

@backup.command(name="compare")
def backup_compare(listing: Path, out: Path) -> None:
    """Compare the three game folders with a `7z l -slt` listing of the full backup (size, CRC32)."""
    from cgls.game import backup_compare as module
    module.main(listing, out)


@backup.command(name="manifest")
def backup_manifest(out: Path | None = None) -> None:
    """Write path, size and SHA-256 of every game content file, for the contributor script."""
    import datetime

    from cgls.game import backup_manifest as module
    module.main(out or WORK / f"game-manifest-{datetime.date.today().isoformat()}.tsv.gz")


@backup.command(name="supplement")
def backup_supplement(diff: Path, out: Path) -> None:
    """Pack the added and changed files of a comparison into a supplement archive (needs 7z)."""
    from cgls.game import backup_supplement as module
    module.main(diff, out)


# story ------------------------------------------------------------------------------------------

@story.command(name="export")
def story_export(json_dir: Path = WORK / "story" / "json", out: Path = WORK / "story" / "lines.tsv") -> None:
    """Export every story line (text, speaker, place) to one table."""
    from cgls.story import export
    export.main(json_dir, out)


@story.command(name="fields")
def story_fields(json_dir: Path = WORK / "story" / "json", out: Path = OFFLINE / "story_command_fields.tsv") -> None:
    """Count the story command types and their fields."""
    from cgls.story import fields
    fields.main(json_dir, out)


@story.command(name="timeline")
def story_timeline(bundles: Path = BUNDLES_TSV, out_dir: Path = OFFLINE) -> None:
    """Survey Timeline tracks and caption lines in the prefab bundles."""
    from cgls.story import timeline
    timeline.main(bundles, out_dir)


@story.command(name="caption-match")
def story_caption_match(captions: Path = OFFLINE / "timeline_captions.tsv", lines: Path = WORK / "story" / "lines.tsv",
                        out: Path = OFFLINE / "caption_story_match.tsv") -> None:
    """Check which movie caption lines also appear in the story JSON."""
    from cgls.story import caption_match
    caption_match.main(captions, lines, out)


# web --------------------------------------------------------------------------------------------

@web.command(name="extract")
def web_extract(work: Path = WORK / "webapp") -> None:
    """Extract the web app and the game data lists from the live web cache (copies it first). Private output."""
    from cgls.web import cache
    cache.main(work)


@web.command(name="files")
def web_files(cache: Path, out: Path, label: str) -> None:
    """Extract every /web/ file from a copy of a Chromium cache folder."""
    from cgls.web import files
    files.main(cache, out, label)


@web.command(name="endpoints")
def web_endpoints(js: Path, out: Path = OFFLINE) -> None:
    """Read endpoints, page models and native commands from one merged web app JS folder."""
    from cgls.web import endpoints
    endpoints.main(js, out)


@web.command(name="image-sheets")
def web_image_sheets(out: Path = WORK / "image-review", group: Annotated[list[str] | None, Parameter(consume_multiple=True)] = None) -> None:
    """Draw contact sheets of the web images, per folder group."""
    from cgls.web import image_sheets
    image_sheets.main(out, group or [])


# quests -----------------------------------------------------------------------------------------

@quests.command(name="definitions")
def quests_definitions(out: Path = OFFLINE / "quests", cache: Annotated[list[Path] | None, Parameter(consume_multiple=True)] = None,
                       captures: Annotated[list[Path] | None, Parameter(consume_multiple=True)] = None) -> None:
    """Collect quest and chapter objects from cached server answers and captures, without account fields.

    Parameters
    ----------
    cache
        Copies of the Chromium Cache folder. Default: every work/webcache-raw/*/Cache.
    captures
        Folders of split captures (*.response.json). Default: every folder in work/captures.
    """
    from cgls.web import quests as module
    folders = cache or sorted((WORK / "webcache-raw").glob("*/Cache"))
    split = captures or sorted(p for p in (WORK / "captures").glob("*") if p.is_dir())
    store = WORK / "contributions" / "store" / "quests"
    module.main(out, *folders, captures=tuple(split), contributed=store if store.is_dir() else None)


@quests.command(name="events")
def quests_events(quests_json: Path = OFFLINE / "quests" / "quests.json", master: Path = WORK / "webapp" / "master",
                  bundles: Path = BUNDLES_TSV, out: Path = OFFLINE) -> None:
    """Map expedition quest ids to story events and list each event's battle map group."""
    from cgls.web import events
    events.main(quests_json, master, bundles, out)


# contrib ----------------------------------------------------------------------------------------

@contrib.command(name="pack")
def contrib_pack(out: Path = WORK / "contrib") -> None:
    """Write the contributor folder, ready to zip: the script, its README and the lists of what we have."""
    from cgls import contributions
    contributions.pack(out)


@contrib.command(name="merge")
def contrib_merge(zips: list[Path]) -> None:
    """Store contributors' send-me.zip files (deduplicated) and apply them for the offline server."""
    from cgls import contributions
    contributions.merge(zips)


@contrib.command(name="apply")
def contrib_apply() -> None:
    """Apply the stored contributions again (after cgls web extract or cgls quests definitions)."""
    from cgls import contributions
    contributions.apply()


# code -------------------------------------------------------------------------------------------

@code.command(name="affectors")
def code_affectors(src: Path = SRC, out: Path = OFFLINE) -> None:
    """Build the affector code table and the parameter positions of every affector class."""
    from cgls.code import affector_positions, affector_table
    affector_table.main(src, out / "affector_codes.tsv")
    affector_positions.main(src, out)


@code.command(name="battle-ui")
def code_battle_ui(src: Path = SRC, out: Path = OFFLINE / "battle_ui_classes.tsv") -> None:
    """List the battle UI and Timeline classes."""
    from cgls.code import battle_ui
    battle_ui.main(src, out)


@code.command(name="strings")
def code_strings(src: Path = SRC, out: Path = OFFLINE / "code_japanese_strings.tsv") -> None:
    """List Japanese string literals in the game code that a player may see."""
    from cgls.code import strings
    strings.main(src, out)


# media ------------------------------------------------------------------------------------------

@media.command(name="voice")
def media_voice(sound: Path, out: Path = WORK / "voice", jobs: int = 4) -> None:
    """Decode the CRI voice banks to FLAC (copies each bank first, resumable). Needs vgmstream and ffmpeg."""
    from cgls.media import voice
    voice.main(sound, out, jobs)


@media.command(name="textures")
def media_textures(out: Path, spec: Annotated[list[str], Parameter(consume_multiple=True)]) -> None:
    """List textures and draw contact sheets for bundle groups (`<prefix>[:<sample>]` or `install`)."""
    from cgls.media import textures
    textures.main(out, spec)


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


@server.command(name="training-data")
def server_training_data(captures: Annotated[list[Path], Parameter(consume_multiple=True)] = [WORK / "captures"],
                         card_util: Path = WORK / "webapp" / "app" / "web" / "js" / "util" / "CardUtil.js",
                         out: Path = OFFLINE / "training.json") -> None:
    """Collect the training rooms from captured answers and the card tables from the client, for our server.

    Parameters
    ----------
    captures
        Folders searched for *.response.json files (split captures; private, only room objects are kept).
    card_util
        The web app's CardUtil.js (exp and growth tables).
    """
    from cgls.server import training
    training.main(captures, card_util, out)


@server.command(name="gacha-data")
def server_gacha_data(captures: Annotated[list[Path], Parameter(consume_multiple=True)] = [WORK / "captures"],
                      out: Path = OFFLINE / "gacha.json") -> None:
    """Collect gacha pools and rates from captured rates popups (gacha/probability), for our server.

    Parameters
    ----------
    captures
        Folders searched for split gacha/probability answers (private; only card ids and rates are kept).
    """
    from cgls.server import gacha
    gacha.main(captures, out)


# vm ---------------------------------------------------------------------------------------------

VM_NAME = "CGLS Test VM"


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
    from cgls.vm import push
    push.scripts(name, guest_user)


@vm.command(name="game")
def vm_game(name: str = VM_NAME, out: Path = WORK / "vm-transfer", repack: bool = False) -> None:
    """Pack the game copy as three zips (reused if present) and copy them into the VM.

    Parameters
    ----------
    repack
        Pack again even if the zips exist (after a game update).
    """
    from cgls.vm import push
    push.game(name, out, repack)


@vm.command(name="cert")
def vm_cert(name: str = VM_NAME, ca: Path = WORK / "certs" / "cgls-ca.crt") -> None:
    """Copy our CA certificate into the VM (import it there as admin)."""
    from cgls.vm import push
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
    from cgls.vm import push
    push.bepinex(name, bepinex, plugin, None if no_corlib else corlib)


@vm.command(name="gpu-driver")
def vm_gpu_driver(name: str = VM_NAME) -> None:
    """Stage this PC's NVIDIA driver in the VM for GPU partitioning."""
    from cgls.vm import push
    push.gpu_driver(name)


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    app()
