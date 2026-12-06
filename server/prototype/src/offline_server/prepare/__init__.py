"""offline-server prepare: build the data the server reads from local copies.

Every step reads only copies on this PC, never the game's server or the live
game folders (except filelist, which reads the .info files in raw_data), and
writes where [content] in server.toml says the server reads it. The inputs
are in [prepare]: the cache copies (copy the web view's Cache folder there by
hand, one folder each), the capture folders and the contribution store.

Steps, in the order they run (training reads CardUtil.js from the web app):
  webapp     the web app and the game data lists (webapp.py)
  web-files  every /web/ file of the cache copies (web_files.py)
  quests     quest and chapter definitions (quests.py)
  challenges mission definitions, next to the quests (challenges.py)
  expeditions expedition area definitions, next to the quests (expeditions.py)
  battles    the battle data of the captured quests (battles.py)
  training   training rooms and card tables (training.py)
  gacha      gacha pools, rates and bonus KMFs (gacha.py)
  filelist   the game's on-demand file list (filelist.py)
"""

from collections.abc import Callable
from pathlib import Path

from offline_server.config import Config
from offline_server.prepare import (
  battles,
  challenges,
  expeditions,
  filelist,
  gacha,
  quests,
  training,
  web_files,
  webapp,
)

STEPS = (
  "webapp",
  "web-files",
  "quests",
  "challenges",
  "expeditions",
  "battles",
  "training",
  "gacha",
  "filelist",
)


def cache_copies(conf: Config) -> list[Path]:
  """The Cache folders of the copies, in name order (name them by date)."""
  folder = conf.prepare.cache_copies
  if folder is None:
    return []
  return [c for c in sorted(folder.glob("*/Cache")) if (c / "data_1").is_file()]


def capture_folders(conf: Config) -> list[Path]:
  """Every capture: the subfolders of the [prepare] captures folders."""
  return [
    d
    for root in conf.prepare.captures
    for d in sorted(root.glob("*"))
    if d.is_dir()
  ]


def web_file(conf: Config, rel: str) -> Path | None:
  """A file of the web app, from the first [content] web folder holding it."""
  for root in conf.content.web:
    if (root / rel).is_file():
      return root / rel
  return None


def needs(value: object, name: str) -> bool:
  if value is None:
    print(f"  skipped: no {name} in server.toml")
    return False
  return True


def step_webapp(conf: Config) -> None:
  copies = cache_copies(conf)
  if not copies:
    print("  skipped: no cache copies ([prepare] cache_copies)")
    return
  if not conf.content.web:
    print("  skipped: no [content] web folder")
    return
  webapp.main(
    copies, conf.content.web[0], conf.content.master, conf.prepare.contributions
  )


def step_web_files(conf: Config) -> None:
  out = conf.prepare.web_files
  if needs(out, "[prepare] web_files") and out is not None:
    web_files.main(cache_copies(conf), out)


def step_quests(conf: Config) -> None:
  out = conf.content.quests
  if needs(out, "[content] quests") and out is not None:
    store = conf.prepare.contributions
    contributed = store / "quests" if store is not None else None
    if contributed is not None and not contributed.is_dir():
      contributed = None
    quests.main(out, cache_copies(conf), capture_folders(conf), contributed)


def step_challenges(conf: Config) -> None:
  out = conf.content.quests
  if needs(out, "[content] quests") and out is not None:
    challenges.main(out, cache_copies(conf), capture_folders(conf))


def step_expeditions(conf: Config) -> None:
  out = conf.content.quests
  if needs(out, "[content] quests") and out is not None:
    expeditions.main(out, cache_copies(conf), capture_folders(conf))


def step_battles(conf: Config) -> None:
  out = conf.content.battles
  if needs(out, "[content] battles") and out is not None:
    battles.main(conf.prepare.captures, out)


def step_training(conf: Config) -> None:
  out = conf.content.training
  if not needs(out, "[content] training") or out is None:
    return
  card_util = web_file(conf, "js/util/CardUtil.js")
  if card_util is None:
    print("  skipped: no js/util/CardUtil.js in [content] web (run webapp)")
    return
  training.main(conf.prepare.captures, card_util, out)


def step_gacha(conf: Config) -> None:
  out = conf.content.gacha
  if needs(out, "[content] gacha") and out is not None:
    gacha.main(conf.prepare.captures, out)


def step_filelist(conf: Config) -> None:
  root, out = conf.content.raw_data, conf.content.filelist
  if (
    needs(root, "[content] raw_data")
    and needs(out, "[content] filelist")
    and root is not None
    and out is not None
  ):
    filelist.main(root, out)


RUN: dict[str, Callable[[Config], None]] = {
  "webapp": step_webapp,
  "web-files": step_web_files,
  "quests": step_quests,
  "challenges": step_challenges,
  "expeditions": step_expeditions,
  "battles": step_battles,
  "training": step_training,
  "gacha": step_gacha,
  "filelist": step_filelist,
}


def run(conf: Config, steps: list[str]) -> None:
  """The given steps (all if none) in their fixed order."""
  unknown = sorted(set(steps) - set(STEPS))
  if unknown:
    raise SystemExit(
      f"unknown step: {', '.join(unknown)} (steps: {', '.join(STEPS)})"
    )
  for step in STEPS:
    if not steps or step in steps:
      print(f"{step}:")
      RUN[step](conf)
