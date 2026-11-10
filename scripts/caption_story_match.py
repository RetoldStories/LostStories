"""Check whether the Timeline caption lines also exist in the story text.

Usage: python -I caption_story_match.py <timeline_captions.tsv> <lines.tsv> <out tsv>

Inputs come from timeline_survey.py and export_story_text.py. Both sides are
normalised (tags, white space, \\n and Japanese quote brackets removed), then
each caption is matched exactly against one story line, else as a substring
of any story line. Output: one row per caption (match, bundle, speaker,
cue_sheet, caption, story_file, length). length counts the characters left
after punctuation is removed: short lines match by chance, so only the long
ones say anything.
"""
import collections
import csv
import re
import sys


def norm(t):
    return re.sub(r"<[^>]*>|\s|\\n|[「」『』]", "", t or "")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    csv.field_size_limit(10**8)
    cap_tsv, story_tsv, out_tsv = sys.argv[1:4]
    with open(cap_tsv, encoding="utf-8") as f:
        caps = list(csv.DictReader(f, delimiter="\t"))
    story = collections.defaultdict(list)
    with open(story_tsv, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            n = norm(r["text"])
            if n:
                story[n].append(r["file"])
    big = "\x00".join(story)
    rows = []
    for c in caps:
        n = norm(c["caption_text"])
        length = len(re.sub(r"[…！？、。!?・ー]", "", n))
        kind = ("empty" if not n else "exact" if n in story
                else "substring" if n in big else "none")
        rows.append([kind, c["bundle"], c["speaker"], c["cue_sheet"],
                     c["caption_text"].replace("\n", "\\n"),
                     story[n][0] if kind == "exact" else "", length])
    with open(out_tsv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["match", "bundle", "speaker", "cue_sheet", "caption",
                    "story_file", "length"])
        w.writerows(rows)
    for kind in ("exact", "substring", "none", "empty"):
        sel = [r for r in rows if r[0] == kind]
        print(f"{kind:9} {len(sel):4}  length>=10: {sum(r[6] >= 10 for r in sel)}")
    print("unique captions", len({r[4] for r in rows}),
          "with cue sheet", sum(1 for r in rows if r[3]))


if __name__ == "__main__":
    main()
