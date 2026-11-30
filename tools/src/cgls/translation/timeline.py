"""Survey the Timeline assets inside the prefab bundles (read-only, local files only).

Run with the UnityPy environment: local/downloads/unitypy/.venv/Scripts/python.exe scripts/timeline_survey.py
Reads every bundle whose catalog id starts with prefab_assets_prefabs or prefab_assets_ui (from
local/work/game/index/bundles.tsv), takes the copy in the game cache (LocalLow/Unity/dmm_ロススト/<name>_<hash>/ ),
and counts MonoBehaviour script names that look like Timeline parts (Track, Clip, Marker, TimelineAsset,
PlayableAsset). Also collects strings of CaptionClip objects when the type tree can be read.
Writes local/work/server/offline/timeline_tracks.tsv (bundle, timeline_assets, track and clip counts) and
local/work/server/offline/timeline_captions.tsv (bundle, speaker, caption_text, cue_sheet). Nothing is written to the game folders.
"""
import collections
import csv
from pathlib import Path
from typing import Any, cast

import UnityPy

from cgls.paths import BUNDLE_CACHE as CACHE


def main(bundles_tsv: Path, out_dir: Path) -> None:
    """Survey the prefab bundles listed in <bundles_tsv>; write two tables to <out_dir>."""
    OUT, OUT_CAP = Path(out_dir) / 'timeline_tracks.tsv', Path(out_dir) / 'timeline_captions.tsv'
    rows: list[tuple[str, str]] = []
    with open(bundles_tsv, encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            n = r['bundle_id'].replace('{Zero.Config.Environment.URL}/', '')
            if n.startswith(('prefab_assets_prefabs', 'prefab_assets_ui')) and r['exists'] == '1':
                rows.append((n, r['cache_file']))

    KINDS = ('Track', 'Clip', 'Marker', 'TimelineAsset', 'PlayableAsset', 'Behaviour')
    total: collections.Counter[str] = collections.Counter()
    # (bundle, the CaptionClip's type tree, or a note that it was unreadable)
    captions: list[tuple[str, Any]] = []
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['bundle', 'timeline_assets', 'tracks_and_clips'])
        for n, cache_file in rows:
            p = CACHE / cache_file
            if not p.exists():
                continue
            try:
                # UnityPy has no type information: its objects are Any.
                env: Any = UnityPy.load(str(p))
            except Exception as x:
                w.writerow([n, 'error', str(x)[:60]])
                continue
            c: collections.Counter[str] = collections.Counter()
            for o in env.objects:
                if o.type.name != 'MonoBehaviour':
                    continue
                try:
                    d = o.read()
                    name: str = d.m_Script.read().m_ClassName
                except Exception:
                    continue
                if any(name.endswith(k) for k in KINDS):
                    c[name] += 1
                    if name == 'CaptionClip':
                        try:
                            captions.append((n, o.read_typetree()))
                        except Exception:
                            captions.append((n, 'typetree unreadable'))
            if c:
                total.update(c)
                w.writerow([n, c.get('TimelineAsset', 0), ' '.join('%s=%d' % kv for kv in sorted(c.items()))])
    with open(OUT_CAP, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['bundle', 'speaker', 'caption_text', 'cue_sheet'])
        for n, t in captions:
            tree = cast(dict[str, Any], t) if isinstance(t, dict) else {}
            tpl: dict[str, Any] = tree.get('template', {})
            w.writerow([n, tpl.get('speaker', ''), tpl.get('captionText', t if isinstance(t, str) else ''),
                        tpl.get('cueSheetPath', '')])
    print('bundles', len(rows), 'timeline assets', total.get('TimelineAsset', 0))
    for k, v in total.most_common():
        print('%5d  %s' % (v, k))
