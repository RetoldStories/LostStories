"""Step gacha: pools and rates from captured rates popups.

Reads split captures (NN_gacha_probability.request.json / .response.json
pairs, the answers of POST gacha/probability) and writes one JSON file
([content] gacha):
  banners   per gachaScheduleId: "pool" (card ids by rarity 1 to 4, from
            gachaDrawList), "lotteries" (displayName and lotteryMap, per
            mille, e.g. 通常 and ★3以上確定時) and "pickupRate" (percent per
            pick-up pilot: the 4-star rate above the others', or null)
  standard  the gachaScheduleId whose pool is the standard one (1001 if
            captured)
  bonusKmf  per cardId the bonus KMF's fields as the answers give them
            (knightmareFrameId, names, first part), for the pilots that
            bring one
Only card ids, rarities and rates are kept; the answers hold no account
data, but the capture folders do, so they stay private. The last capture of
a banner wins.
"""

import json
from pathlib import Path

from offline_server.wire import Json

STANDARD = 1001
KMF_FIELDS = (
  "knightmareFrameId",
  "knightmareFrameJpName",
  "knightmareFrameEnName",
  "firstKnightmareFrameCustomizeId",
  "firstKnightmareFrameCustomizeFieldId",
  "firstKnightmareFrameCustomizeFieldTypeNo",
)


def pickup_rate(answer: Json) -> float | None:
  """The rate of the 4-star pick-ups, if some 4 stars have a higher rate
  than the rest."""
  lotteries: list[Json] = answer.get("gachaProbabilityList") or [{}]
  entries: list[Json] = lotteries[0].get("cardProbabilityList") or []
  rates = sorted(
    {
      float(e["probability"])
      for e in entries
      if e["gachaResult"]["rarity"] == 4
    }
  )
  return rates[-1] if len(rates) > 1 else None


def bonus_kmfs(capture_dirs: list[Path]) -> dict[int, Json]:
  """cardId -> the bonus KMF fields, from every captured rates answer."""
  found: dict[int, Json] = {}
  for folder in capture_dirs:
    responses = Path(folder).rglob("*_gacha_probability.response.json")
    for response in sorted(responses):
      try:
        answer: Json = json.loads(response.read_text(encoding="utf-8"))
      except (OSError, ValueError):
        continue
      cards: list[Json] = answer.get("gachaDrawList") or []
      for card in cards:
        if card.get("knightmareFrameId"):
          found[card["cardId"]] = {k: card[k] for k in KMF_FIELDS if k in card}
  return found


def banners(capture_dirs: list[Path]) -> dict[int, Json]:
  found: dict[int, Json] = {}
  for folder in capture_dirs:
    requests = Path(folder).rglob("*_gacha_probability.request.json")
    for request in sorted(requests):
      response = request.with_name(
        request.name.replace(".request.", ".response.")
      )
      try:
        body = json.loads(request.read_text(encoding="utf-8"))
        schedule: int = body["gachaScheduleId"]
        answer: Json = json.loads(response.read_text(encoding="utf-8"))
      except (OSError, ValueError, KeyError):
        continue
      pool: dict[str, list[int]] = {str(r): [] for r in (1, 2, 3, 4)}
      cards: list[Json] = answer.get("gachaDrawList") or []
      for card in cards:
        pool[str(card["rarity"])].append(card["cardId"])
      lotteries: list[Json] = answer.get("gachaProbabilityList") or []
      found[schedule] = {
        "pool": {r: sorted(ids) for r, ids in pool.items()},
        "pickupRate": pickup_rate(answer),
        "lotteries": [
          {"displayName": x["displayName"], "lotteryMap": x["lotteryMap"]}
          for x in lotteries
        ],
      }
  return found


def main(captures: list[Path], out: Path) -> None:
  found = banners(captures)
  if not found:
    names = ", ".join(map(str, captures))
    raise SystemExit(f"no gacha/probability answers found in {names}")
  standard = STANDARD if STANDARD in found else min(found)
  out.parent.mkdir(parents=True, exist_ok=True)
  kmfs = bonus_kmfs(captures)
  out.write_text(
    json.dumps(
      {
        "banners": {str(k): v for k, v in sorted(found.items())},
        "standard": standard,
        "bonusKmf": {str(k): v for k, v in sorted(kmfs.items())},
      },
      ensure_ascii=False,
      indent=1,
    ),
    encoding="utf-8",
  )
  for schedule, banner in sorted(found.items()):
    pool: dict[str, list[int]] = banner["pool"]
    sizes = {r: len(ids) for r, ids in pool.items()}
    names = [x["displayName"] for x in banner["lotteries"]]
    print(
      f"  banner {schedule}: pool {sizes}, lotteries {names},"
      f" pick-up rate {banner['pickupRate']}"
    )
  print(
    f"  {len(found)} banners, standard pool from {standard},"
    f" {len(kmfs)} pilots with a bonus KMF"
  )
