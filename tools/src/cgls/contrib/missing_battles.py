"""Write the list of battles contributors should still record (contrib/missing-battles.md).

A battle counts when its quest has a finish condition, we have no `battle/start` answer for it,
and the game still offers it: quests of events that have closed, expeditions, the tutorial and
the retired daily quests 501 to 504 are left out (docs/project/95-missing-battles.md). Sources:
the server's quests and battles (OFFLINE) and the master lists of the web app (WEB).
"""
import datetime
import itertools
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from cgls.paths import OFFLINE, WEB

type Json = dict[str, Any]

# (quest type, section title) in the order of the file.
SECTIONS = (
    ("MAIN", "Story, main quests"),
    ("CHALLENGE", "Challenge towers"),
    ("ENTANGLE", "Entangle"),
    ("ENTANGLE_CHALLENGE", "Entangle, limited challenge"),
    ("SIDE", "Side stories"),
    ("SIDE_CHALLENGE", "Side stories, challenge"),
    ("ANOTHER_CHARA", "Another story (character)"),
    ("ANOTHER_SIDE", "Another story (side)"),
)
INTRO = """# Missing battles: what to record

Thank you for recording! This list shows the battles whose data the maintainer still lacks, by their names in the game. Only battles that can still be started are listed (battles of ended events are left out).

## How to record a battle

1. Start your recording as described in README.txt (section RECORDINGS).
2. In the game, open the quest, press the start button and, when the battle has loaded, **retire** from the pause menu. You do not need to play or win it. (The game may charge stamina for the start; that is expected.)
3. Do this for each battle of the group, then stop the recording. Name the recording after the group (for example `main-2-ch1`).
4. A battle you cannot open yet is simply skipped.

Each line is `- [ ] name (id)`: tick it off when done. The name is what the game shows; the id is the internal number.
"""
OUTRO = (
    "Not listed: battles of events that have ended (the game no longer offers them), expedition quests "
    "(probably not battles), the tutorial (needs a new account) and the old daily quests `501` to `504` "
    "(replaced by `510` to `519`, which are done)."
)


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(name: str) -> list[Json]:
    """The rows of one master list of the web app."""
    return cast(list[Json], load(WEB / "webapp" / "master" / f"{name}.json"))


def is_open(quest: Json, close_dates: dict[int, str], today: str) -> bool:
    """Quests without an event are taken as permanent; others while their event has not closed."""
    event = quest.get("eventId")
    return event is None or close_dates.get(cast(int, event), "") > today


def main(out: Path) -> None:
    quests = cast(dict[str, Json], load(OFFLINE / "quests" / "quests.json"))
    chapters = cast(dict[str, Json], load(OFFLINE / "quests" / "chapters.json"))
    covered = set(cast(Json, load(OFFLINE / "battles.json"))["quests"])
    today = datetime.date.today().isoformat()
    close_dates = {
        cast(int, event["eventId"]): cast(str, event["schedule"]["closeDate"])[:10] for event in load_rows("eventList")
    }
    tower_names = {
        cast(int, row["challengeQuestDescriptionId"]): cast(str, row["name"])
        for row in load_rows("challengeQuestDescriptionList")
    }
    tower_of = {
        cast(int, row["questId"]): tower_names.get(cast(int, row["challengeQuestDescriptionId"]), "")
        for row in load_rows("challengeQuestDetailList")
    }
    types = dict(SECTIONS)
    missing: defaultdict[str, list[int]] = defaultdict(list)
    for key, quest in quests.items():
        kind = cast(str, quest["questType"])
        if kind in types and key not in covered and quest.get("questFinishConditionId") and is_open(quest, close_dates, today):
            missing[kind].append(int(key))

    def heading(kind: str, group: int, first: int) -> str:
        """The title of a group: chapter, tower or event name where the master data has one."""
        if kind == "MAIN":
            part, number = int(str(group)[0]), int(str(group)[1:])
            for chapter in chapters.values():
                if chapter["chapterType"] == "MAIN" and chapter.get("partId") == part and str(chapter["chapterNo"]) == str(number):
                    return f"Part {part}, chapter {number} {chapter['title']}"
            return f"Part {part}, chapter {number}"
        if kind == "CHALLENGE":
            return f"Tower {group} {tower_of.get(first, '')}".strip()
        if kind in ("SIDE", "SIDE_CHALLENGE"):
            for chapter in chapters.values():
                if chapter["chapterType"] == "SIDE" and str(chapter["chapterNo"]) == str(group - 940):
                    return f"Chapter {group - 940} {chapter['title']}"
        if kind in ("ENTANGLE", "ENTANGLE_CHALLENGE"):
            chapter = chapters.get(str(200 + group - 960))
            if chapter and chapter["chapterType"] == "ENTANGLE":
                return f"Event {chapter['title']}"
        return f"Group {group}"

    lines = [INTRO]
    total = 0
    for kind, title in SECTIONS:
        ids = sorted(missing[kind])
        if not ids:
            continue
        lines += [f"## {title} ({len(ids)} battles)", ""]
        for group, members in itertools.groupby(ids, key=lambda quest_id: quest_id // 1000):
            battles = list(members)
            noun = "battle" if len(battles) == 1 else "battles"
            lines += [f"### {heading(kind, group, battles[0])} (`{battles[0]}` to `{battles[-1]}`, {len(battles)} {noun})", ""]
            lines += [f"- [ ] {quests[str(quest_id)]['name']} (`{quest_id}`)" for quest_id in battles]
            lines.append("")
        print(f"  {title}: {len(ids)}")
        total += len(ids)
    lines += [f"Total: {total} battles.", "", OUTRO]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{total} battles -> {out}")
