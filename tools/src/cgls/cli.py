"""The `cgls` command: every analysis tool of this project behind one CLI.

The groups follow the sections of the project's book (docs/): the game, translation, the server
(analysis and its test VM; the server's own commands are in offline-server), contributors, the
backup. Run it from the project root (<repo>) or set
CGLS_ROOT; CGLS_GAME overrides the game folder found. Defaults point
at the usual places under local/work/ (layout: docs/tooling/54-work-folder.md). Every command only reads the game folders; outputs go to local/work/
or local/backup/.
"""
import io
import sys
from pathlib import Path
from typing import Annotated

from cyclopts import App, Parameter

from cgls import __version__
from cgls.paths import (BUNDLE_TEXTURES, BUNDLES_TSV, CERTS, CONTRIB_PACKAGE, IMAGE_REVIEW, MANIFESTS, OFFLINE, ROOT, SRC,
                        STORY, TOOLS, VM_TRANSFER, VOICE, WEBAPP)

app = App(name="cgls", help="Analysis tools for Code Geass: Lost Stories.", version=__version__)
game = app.command(App(name="game", help="The installed game: catalogs, bundles, files and tables from its code."))
translation = app.command(App(name="translation", help="Story text, story commands, captions, text in images, voices."))
server = app.command(App(name="server", help="Our offline server project: the game's web API, its events, the test VM."))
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
def translation_image_sheets(out: Path = IMAGE_REVIEW,
                             group: Annotated[list[str] | None, Parameter(consume_multiple=True)] = None) -> None:
    """Draw contact sheets of the web images, per folder group (text in images)."""
    from cgls.translation import image_sheets
    image_sheets.main(out, group or [])


@translation.command(name="textures")
def translation_textures(spec: Annotated[list[str], Parameter(consume_multiple=True)],
                         out: Path = BUNDLE_TEXTURES) -> None:
    """List textures and draw contact sheets for bundle groups (`<prefix>[:<sample>]` or `install`)."""
    from cgls.translation import textures
    textures.main(out, spec)


@translation.command(name="voice")
def translation_voice(sound: Path, out: Path = VOICE, jobs: int = 4) -> None:
    """Decode the CRI voice banks to FLAC (copies each bank first, resumable). Needs vgmstream and ffmpeg."""
    from cgls.translation import voice
    voice.main(sound, out, jobs)


# server -----------------------------------------------------------------------------------------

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
def vm_game(name: str = VM_NAME, out: Path = VM_TRANSFER, repack: bool = False) -> None:
    """Pack the game copy as three zips (reused if present) and copy them into the VM.

    Parameters
    ----------
    repack
        Pack again even if the zips exist (after a game update).
    """
    from cgls.server.vm import push
    push.game(name, out, repack)


@vm.command(name="cert")
def vm_cert(name: str = VM_NAME, ca: Path = CERTS / "cgls-ca.crt") -> None:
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


@vm.command(name="push")
def vm_push(name: str = VM_NAME, guest_user: str = "Test", ca: Path = CERTS / "cgls-ca.crt",
            bepinex: Path = TOOLS / "BepInEx",
            plugin: Path = ROOT / "plugins" / "CglsRedirect" / "bin" / "CglsRedirect.dll",
            corlib: Path = TOOLS / "corlib-2021.3", no_corlib: bool = False,
            game: bool = False, out: Path = VM_TRANSFER, repack: bool = False, gpu_driver: bool = False) -> None:
    """Push what the VM needs in one command: scripts, CA certificate, BepInEx and the plugin.

    Parameters
    ----------
    game
        Also pack and copy the three game zips (about 27 GB, first-time setup only).
    repack
        With game: pack again even if the zips exist.
    gpu_driver
        Also stage this PC's NVIDIA driver (after every driver update on this PC).
    """
    from cgls.server.vm import push
    push.everything(name, guest_user, ca, bepinex, plugin, None if no_corlib else corlib, game, out, repack, gpu_driver)


@vm.command(name="gpu-driver")
def vm_gpu_driver(name: str = VM_NAME) -> None:
    """Stage this PC's NVIDIA driver in the VM for GPU partitioning."""
    from cgls.server.vm import push
    push.gpu_driver(name)


# contrib ----------------------------------------------------------------------------------------

@contrib.command(name="pack")
def contrib_pack(out: Path = CONTRIB_PACKAGE) -> None:
    """Write the contributor folder, ready to zip: the script, its README and the lists of what we have."""
    from cgls.contrib import contributions
    contributions.pack(out)


@contrib.command(name="manifest")
def contrib_manifest(out: Path | None = None, game: Path | None = None) -> None:
    """Write path, size and SHA-256 of every game content file, the contributor script's game file list.

    Parameters
    ----------
    game
        The game's install folder (holding ロススト.exe). Default: CGLS_GAME, else the game's settings.
    """
    import datetime

    from cgls.contrib import manifest
    manifest.main(out or MANIFESTS / f"game-manifest-{datetime.date.today().isoformat()}.tsv.gz", game)


@contrib.command(name="missing-battles")
def contrib_missing_battles(out: Path | None = None) -> None:
    """Write the battles contributors should still record, by name (default: contrib/missing-battles.md).

    Needs the quests and battles of `offline-server prepare`/`cargo manager bootstrap` and the web app's master lists.
    Leaves out battles of closed events, expeditions, the tutorial and the retired daily quests 501 to 504.
    """
    from cgls.contrib import missing_battles
    missing_battles.main(out or ROOT / "contrib" / "missing-battles.md")


@contrib.command(name="merge")
def contrib_merge(zips: list[Path], *, no_verify: bool = False) -> None:
    """Store contributors' send-me.zip files (deduplicated); offline-server prepare uses them.

    Each zip is first checked against its report.tsv (size, SHA-256, CRC of every game file); one that fails is refused.

    Parameters
    ----------
    no_verify
        Store without that check (it hashes every file: 19 s for a 7 GB zip).
    """
    from cgls.contrib import contributions
    contributions.merge(zips, verify=not no_verify)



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
