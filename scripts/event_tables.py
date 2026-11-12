"""Map expedition quest event ids to story events and list each event's battle map group.

Usage: python -I event_tables.py <quests.json> <master dir> <bundles.tsv> <out dir>
Inputs: quests.json from quest_definitions.py, endEventList.json and eventList.json from the
master snapshot, bundles.tsv from catalog_index.py. Rule (verified for events 1720 and 1740):
an event's expedition quests use eventId = story id + 1, reruns reuse the old story id.
Writes <out dir>/expedition_events.tsv and <out dir>/event_map_groups.tsv.
"""
import collections
import csv
import json
import os
import re
import sys


def main(quests_path, master, bundles, out):
    with open(quests_path, encoding="utf-8") as file:
        quests = json.load(file).values()
    events = []
    for name in ("endEventList.json", "eventList.json"):
        with open(os.path.join(master, name), encoding="utf-8") as file:
            events += json.load(file)
    stories = {}
    for event in events:
        if event["eventType"] != "STORY":
            continue
        story = int(event["initStoryId"].rsplit("_", 1)[1]) if event.get("initStoryId") else event["eventId"]
        entry = stories.setdefault(story, [event["name"], [], (event.get("schedule") or {}).get("startDate", "")[:10]])
        entry[1].append(str(event["eventId"]))
    with open(bundles, encoding="utf-8") as file:
        maps = sorted(row["bundle_id"].rsplit("battlemapdata_", 1)[1].split(".")[0]
                      for row in csv.DictReader(file, delimiter="\t") if "/battlemapdata_" in row["bundle_id"])
    used = collections.defaultdict(set)
    expedition = collections.defaultdict(list)
    for quest in quests:
        if quest.get("mapDataNo"):
            used[str(quest["mapDataNo"])].add(quest["questType"])
        if quest.get("questType") == "EXPEDITION" and quest.get("eventId"):
            expedition[quest["eventId"]].append(quest)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "expedition_events.tsv"), "w", encoding="utf-8", newline="") as events_file, \
            open(os.path.join(out, "event_map_groups.tsv"), "w", encoding="utf-8", newline="") as groups_file:
        events_file.write("quest_event_id\tstory_id\tevent_name\tevent_ids\tfirst_start\tquests\tmap_groups\n")
        groups_file.write("quest_event_id\tevent_name\tmap_group\tmaps\tused_by_expedition\tused_by_event_story\tunused_maps\n")
        for event_id in sorted(expedition):
            name, ids, start = stories.get(event_id - 1, ["", [], ""])
            groups = sorted({str(quest["mapDataNo"])[:4] for quest in expedition[event_id]})
            events_file.write(f"{event_id}\t{event_id - 1}\t{name}\t{','.join(ids)}\t{start}\t"
                              f"{len(expedition[event_id])}\t{' '.join(groups)}\n")
            for group in groups:
                members = [m for m in maps if re.fullmatch(group + r"\d{3}", m)]
                story_maps = [m for m in members if "EVENT" in used[m]]
                unused = [m for m in members if not used[m]]
                groups_file.write(f"{event_id}\t{name}\t{group}\t{len(members)}\t"
                                  f"{sum('EXPEDITION' in used[m] for m in members)}\t"
                                  f"{' '.join(story_maps)}\t{' '.join(unused)}\n")
    print("expedition event ids", len(expedition), "named", sum(1 for e in expedition if e - 1 in stories))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:])
