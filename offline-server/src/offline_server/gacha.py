"""Gacha (docs/43-gacha.md): banners on the gacha pages, pulls, pick-ups,
the rates popup.

Banners are the saved master list gachaScheduleList plus our own
(HOUSE_BANNERS); cards come from cardList. Pools and rates come from
[content] gacha, made by `cgls server gacha-data` from captured rates popups
(gacha/probability). Verified there: the rarity rates (normal 3 / 15 / 40 / 42
percent for 4 to 1 stars, the 3-star-or-better lottery 3 / 97), an even rate
within a rarity, the standard pool (9 / 19 / 32 / 167 pilots), and on a
selectable banner its selectableCardList as 4-star pool with the chosen
pilots sharing half of the 4-star rate. A 10-pull draws nine cards from the
first lottery and one from the second (banner notes), shuffled. From the pull captures
(verified): a pull costs its kind's needQuantity of needPointKind, adds the
pull count to the banner's gacha points, adds a new card as a whole
userCardList row, and adds 15 limit-break quantity per duplicate.

Each banner gets lotteries: a display name, the rarity rates (per mille)
and a rate per card. Pulls and the rates popup use the same lotteries.

Guesses, marked as such in the docs:
  banners without a captured popup: the standard pool and rates, a
    selectable banner's list as its 4-star pool, a PICKUP banner's
    bonusCardIdList, each pick-up at PICKUP_RATE (from appmedia.jp),
  without any captured data: the inferred pool (inferred_pool),
  MONEY is paid from PRESENTED_MONEY, then EXTRA_MONEY, then MONEY,
  a new card's character and default costume are added if missing,
  the animation values (direction1, 3, 4) follow the captured ones; the
    pieces are the pilots' attributes and colours (verified), without
    promotions (PROMOTION_CHANCE, your decision).
Our own banners (HOUSE_BANNERS): a test PICKUP banner with a limited pilot.
Exchange: gacha/exchange spends a banner's points on its offers.
Not built: the gacha history. Bonus KMFs only for pilots whose
bonus is captured (gacha.json bonusKmf).
"""

import json
import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import NotRequired, TypedDict

from offline_server import seed
from offline_server.actions import RANDOM, Action, ActionError, Random, action
from offline_server.store import now
from offline_server.wire import Body, Json, as_json, json_list, json_obj

# Rates in per mille, as the popup's lotteryMap (the captured values; used
# when a banner has no captured rates of its own).
NORMAL: Json = {
  "displayName": "通常",
  "lotteryMap": {"CARD_4": 30, "CARD_3": 150, "CARD_2": 400, "CARD_1": 420},
}
GUARANTEED: Json = {
  "displayName": "★3以上確定時",
  "lotteryMap": {"CARD_4": 30, "CARD_3": 970},
}
FOUR_STARS: Json = {"displayName": "通常", "lotteryMap": {"CARD_4": 1000}}
# Rate of each pick-up pilot in percent, out of the normal 3 percent for 4
# stars, for banners without a captured rate: 1 percent, as the fan site
# appmedia.jp gives for a selectable W-pick-up banner (your decision,
# 2026-11-15: take its rates as correct). A captured banner keeps its own
# (1795: 0.75 each).
PICKUP_RATE = 1.0
NORMAL_FOUR_STARS = 3.0
# Banners with a fixed rate-up instead of a choice: their rate-up pilots are
# bonusCardIdList (GachaTop.js shows them as the banner's pick-ups).
RATE_UP_TYPES = ("PICKUP", "NONSELECTABLE_STEPUP")
DUPLICATE_LIMIT_BREAK = 15
# The present box comment of an exchanged reward (made up).
EXCHANGE_COMMENT = "スカウト交換所での交換報酬です。"
FREE_FIRST = ["PRESENTED_MONEY", "EXTRA_MONEY", "MONEY"]
PAID: dict[str, list[str]] = {"PURCHASED_MONEY": ["MONEY"]}


# Our own banners, not from the game: a PICKUP banner per entry, copied from
# an existing banner (template: its look, art and costs) with new ids. Its
# rate-up pilots should be limited, i.e. not in the standard pool, so only
# this banner gives them (your decision, 2026-11-15).
class HouseBanner(TypedDict):
  id: int
  template: int
  rateUp: list[int]
  description: str
  # (reward code, gacha points); none: no exchange offers
  exchange: NotRequired[list[tuple[str, int]]]


HOUSE_BANNERS: list[HouseBanner] = [
  {
    "id": 9001,
    "template": 1001,
    "rateUp": [103048],  # Kallen, ナイトオブイレヴン (Knight of Eleven)
    "description": "期間限定パイロット「ナイトオブイレヴン」紅月カレン ピックアップ！",
    # Its exchange: the limited pilot for 200 points as on the selectable
    # banners, and the template banner's 4-star ticket for 100 (your
    # decision, 2026-11-15).
    "exchange": [("CARD_103048_1", 200), ("ITEM_GACHA_RANK_4_TICKET_1", 100)],
  },
]

# Card ids by rarity (1 to 4).
type Pool = dict[int, list[int]]
# (displayName, lotteryMap, {cardId: percent})
type Lottery = tuple[str, dict[str, int], dict[int, float]]


class Captured(TypedDict):
  """A banner's captured pool and rates (cgls server gacha-data)."""

  pool: Pool
  lotteries: list[Json]
  pickupRate: float | None


@dataclass
class GachaData:
  cards: dict[int, Json]
  charas: dict[int, Json]
  schedules: dict[int, Json]
  exchange: list[Json]
  kmfs: dict[int, Json]
  items: dict[str, Json]
  # KMF parts by knightmareFrameId
  parts: dict[int, list[Json]]
  # The KMF fields of a card entry, by cardId
  bonus_kmf: dict[int, Json]
  captured: dict[int, Captured]
  standard: Pool
  rates: list[Json]


DATA: GachaData | None = None


def data() -> GachaData:
  """The loaded gacha data; an error popup while it is not configured."""
  if DATA is None:
    raise ActionError("エラー", "スカウトは準備中です。")
  return DATA


def house_offers(entry: HouseBanner) -> list[Json]:
  """A house banner's exchange offers, in the form of gachaExchangeList."""
  return [
    {
      "gachaExchangeId": entry["id"] * 100 + i,
      "gachaScheduleIds": str(entry["id"]),
      "rewardCodes": reward,
      "needGachaPoint": points,
      "sortKey": i,
    }
    for i, (reward, points) in enumerate(entry.get("exchange", []), 1)
  ]


def web_alias(rel: str) -> str:
  """A web file path, with our own banners' images replaced by their
  template banner's (the client asks for e.g.
  image/gacha/title/attention_scout_<banner id>.webp)."""
  for entry in HOUSE_BANNERS:
    own, template = f"_{entry['id']}.", f"_{entry['template']}."
    if rel.startswith("image/gacha/") and own in rel:
      return rel.replace(own, template)
  return rel


def house_banner(entry: HouseBanner, schedules: dict[int, Json]) -> Json | None:
  """A PICKUP banner from a template banner, or None if it is missing."""
  template = schedules.get(entry["template"])
  if template is None:
    return None
  banner_id = entry["id"]
  banner: Json = json.loads(json.dumps(template))
  banner.update(
    id=banner_id,
    gachaType="PICKUP",
    bonusCardIdList=list(entry["rateUp"]),
    displayCardIdList=list(entry["rateUp"]),
    displayOrder=0,
    gachaDescription=entry["description"],
  )
  banner.setdefault("stillImageId", f"{entry['template']}0")
  for i, kind in enumerate(banner["gachaKindList"], 1):
    kind.update(gachaKindId=banner_id * 10 + i, gachaScheduleId=banner_id)
  return banner


def inferred_pool(
  cards: dict[int, Json], schedules: dict[int, Json], limited: set[int]
) -> Pool:
  """The standard pool without captured data: every playable card of 1 to 3
  stars, and the 4 stars of the selectable banners' lists. Too big: the
  captured standard pool has 32 and 167 where this gives 73 and 340."""
  normal = [
    c
    for c in cards.values()
    if c.get("rarity") and not c.get("heroFlag") and not c.get("mobFlag")
  ]
  pool = {
    n: sorted(c["cardId"] for c in normal if c["rarity"]["rarityNum"] == n)
    for n in (1, 2, 3)
  }
  listed: set[int] = {
    x["id"]
    for s in schedules.values()
    for x in json_list(s, "selectableCardList")
  }
  pool[4] = sorted(listed & set(cards) - limited)
  return pool


def load_captured(
  path: Path | None, cards: dict[int, Json]
) -> tuple[dict[int, Captured], int | None, dict[int, Json]]:
  """Captured pools and rates by banner id, the standard banner's id, and
  the pilots' bonus KMFs (cardId: the KMF fields of a card entry)."""
  if path is None or not Path(path).is_file():
    return {}, None, {}
  raw: Json = json.loads(Path(path).read_text(encoding="utf-8"))
  banners: dict[int, Captured] = {
    int(k): {
      "pool": {
        int(r): [c for c in ids if c in cards] for r, ids in v["pool"].items()
      },
      "lotteries": v["lotteries"],
      "pickupRate": v.get("pickupRate"),
    }
    for k, v in raw["banners"].items()
  }
  bonus: dict[int, Json] = {
    int(k): v for k, v in json_obj(raw, "bonusKmf").items()
  }
  standard: int | None = raw.get("standard")
  return banners, standard, bonus


def configure(
  master: Path,
  data: Path | None = None,
  house: list[HouseBanner] = HOUSE_BANNERS,
) -> None:
  """Load banners and cards from the master lists, pools and rates from data
  (cgls server gacha-data; None: the inferred pool and the fixed rates)."""
  global DATA

  def load(name: str) -> list[Json]:
    return json.loads((Path(master) / f"{name}.json").read_text("utf-8"))

  cards: dict[int, Json] = {c["cardId"]: c for c in load("cardList")}
  schedules: dict[int, Json] = {s["id"]: s for s in load("gachaScheduleList")}
  limited: set[int] = set()
  exchange = load("gachaExchangeList")
  for entry in house:
    banner = house_banner(entry, schedules)
    if banner and all(c in cards for c in entry["rateUp"]):
      schedules[banner["id"]] = banner
      limited |= set(entry["rateUp"])
      exchange += house_offers(entry)
  captured, standard_id, bonus = load_captured(data, cards)
  parts: dict[int, list[Json]] = {}
  for part in load("knightmareFrameCustomizeList"):
    parts.setdefault(part["knightmareFrameId"], []).append(part)
  standard = captured.get(standard_id) if standard_id is not None else None
  DATA = GachaData(
    cards=cards,
    charas={c["charaId"]: c for c in load("charaList")},
    schedules=schedules,
    exchange=exchange,
    kmfs={k["knightmareFrameId"]: k for k in load("knightmareFrameList")},
    items={i["itemId"]: i for i in load("itemList")},
    parts=parts,
    bonus_kmf=bonus,
    captured=captured,
    standard=standard["pool"]
    if standard
    else inferred_pool(cards, schedules, limited),
    rates=standard["lotteries"] if standard else [NORMAL, GUARANTEED],
  )


# Pages ---------------------------------------------------------------------


def page_fields(name: str, rows: Callable[[str], list[Json]]) -> Json:
  """Fields the gacha pages carry besides their models; rows(model) loads
  the account's rows."""
  if DATA is None or name not in ("GachaTop", "GachaResult"):
    return {}
  out: Json = {
    "gachaScheduleList": list(DATA.schedules.values()),
    "userGachaGroupList": rows("userGachaGroupList"),
  }
  if name == "GachaTop":
    out["gachaExchangeList"] = DATA.exchange
  return out


# Lotteries -----------------------------------------------------------------


def banner_pool(schedule: Json) -> Pool:
  """Card ids by rarity (1 to 4) a banner gives."""
  gd = data()
  captured = gd.captured.get(schedule["id"])
  source = captured["pool"] if captured else gd.standard
  pool = {r: list(ids) for r, ids in source.items()}
  if schedule["gachaType"] == "SELECTABLE" and not captured:
    pool[4] = [
      x["id"] for x in schedule["selectableCardList"] if x["id"] in gd.cards
    ]
  if schedule["gachaType"] in RATE_UP_TYPES:
    rate_up = [
      c for c in json_list(schedule, "bonusCardIdList") if c in gd.cards
    ]
    pool[4] = sorted(set(pool.get(4, [])) | set(rate_up))
  return pool


def pick_ups(schedule: Json, chosen: Iterable[int]) -> list[int]:
  if schedule["gachaType"] == "SELECTABLE":
    return list(chosen)
  if schedule["gachaType"] in RATE_UP_TYPES:
    return json_list(schedule, "bonusCardIdList")
  return []


def banner_rates(schedule: Json, kind: Json | None = None) -> list[Json]:
  captured = data().captured.get(schedule["id"])
  if captured:
    return captured["lotteries"]
  kinds: list[Json] = [kind] if kind else schedule.get("gachaKindList", [])
  if kinds and all("RANK_4" in (k.get("itemId") or "") for k in kinds):
    return [FOUR_STARS]
  return data().rates


def lotteries(
  schedule: Json, chosen: Iterable[int], kind: Json | None = None
) -> list[Lottery]:
  """[(displayName, lotteryMap, {cardId: percent})] for a banner."""
  pool = banner_pool(schedule)
  ups = [c for c in pick_ups(schedule, chosen) if c in pool.get(4, [])]
  captured = data().captured.get(schedule["id"])
  rate = captured["pickupRate"] if captured else None
  share = (rate or PICKUP_RATE) / NORMAL_FOUR_STARS
  share = min(share, 1 / len(ups)) if ups else 0
  out: list[Lottery] = []
  for lottery in banner_rates(schedule, kind):
    rates: dict[int, float] = {}
    lottery_map: dict[str, int] = lottery["lotteryMap"]
    for key, per_mille in lottery_map.items():
      stars = int(key.split("_")[1])
      ids = pool.get(stars, [])
      percent = per_mille / 10
      rest = [c for c in ids if c not in ups] if stars == 4 else ids
      if stars == 4 and ups:
        for c in ups:
          rates[c] = percent * share
        percent *= 1 - share * len(ups)
      for c in rest:
        rates[c] = percent / len(rest)
    out.append((lottery["displayName"], lottery_map, rates))
  return out


def draw_cards(
  schedule: Json, kind: Json, chosen: Iterable[int], rng: Random
) -> list[int]:
  """A 10-pull draws nine cards from the first lottery and one from the
  second (the banner notes), in random order: the real server shuffles them,
  the guaranteed card shows in any position (17 captured 10-pulls); other
  pulls use the first."""
  times = 10 if kind["beanKind"].endswith("10") else 1
  lots = lotteries(schedule, chosen, kind)
  out: list[int] = []
  for i in range(times):
    _, _, rates = lots[1] if i == 9 and len(lots) > 1 else lots[0]
    out.append(rng.choices(list(rates), weights=list(rates.values()))[0])
  rng.shuffle(out)
  return out


def truncated(percent: float) -> str:
  """A rate as the real server writes it: cut after the fifth decimal, always
  five decimals ("0.75000")."""
  return f"{math.floor(percent * 100000) / 100000:.5f}"


def card_entry(card_id: int) -> Json:
  gd = data()
  card = gd.cards[card_id]
  chara = gd.charas.get(card["charaId"], {})
  return {
    "cardId": card_id,
    "heroFlag": card.get("heroFlag", False),
    "rarity": card["rarity"]["rarityNum"],
    "jpName": chara.get("fullName", ""),
    "enName": chara.get("enFullName", ""),
    "title": card.get("name", ""),
    "attribute": card.get("attribute"),
    **gd.bonus_kmf.get(card_id, {}),
  }


def schedule_of(body: Body) -> Json:
  gd = data()
  body = as_json(body)
  schedule_id = body.get("gachaScheduleId")
  schedule = (
    gd.schedules.get(schedule_id) if isinstance(schedule_id, int) else None
  )
  if schedule is None:
    raise ActionError("エラー", "このスカウトは利用できません。")
  return schedule


def chosen_cards(act: Action, schedule: Json) -> list[int]:
  group = schedule.get("gachaGroupId")
  row = act.find("userGachaGroupList", group) if group else None
  return (row or {}).get("cardIds") or []


@action("gacha/probability")
def probability(act: Action, body: Body) -> None:
  """The rates popup: every pilot of the banner and its rate per lottery."""
  schedule = schedule_of(body)
  lots = lotteries(schedule, chosen_cards(act, schedule))
  ids = sorted({c for r in banner_pool(schedule).values() for c in r})
  act.extra["gachaDrawList"] = [card_entry(c) for c in ids]
  act.extra["gachaProbabilityList"] = [
    {
      "displayName": name,
      "lotteryMap": lottery_map,
      "cardProbabilityList": [
        {
          "gachaResult": card_entry(c),
          "probability": truncated(rates.get(c, 0)),
        }
        for c in ids
      ],
    }
    for name, lottery_map, rates in lots
  ]


# Pulls ---------------------------------------------------------------------


def pay(act: Action, kind: Json) -> None:
  cost = kind["needQuantity"]
  point = kind["needPointKind"]
  if point == "ITEM":
    sources: list[str] = [kind["itemId"]]
  else:
    sources = PAID.get(point, FREE_FIRST)
  rows = [act.find("userItemList", i) for i in sources]
  if sum(r["quantity"] for r in rows if r) < cost:
    raise ActionError("エラー", "スカウトに必要なアイテムが足りません。")
  for row in rows:
    if row is None or cost == 0:
      continue
    used = min(row["quantity"], cost)
    if used:
      row["quantity"] -= used
      cost -= used
      act.put("userItemList", row)


def give_kmf(act: Action, card_id: int, entry: Json, created: str) -> None:
  """The pulled pilot's bonus KMF, if it brings one: a KMF the account owns
  becomes +1 core luminous (its userKnightmareFrameKeyList row; keyNum in the
  entry, verified); a new one is added with all its parts, the first
  selected, like a new pilot (your decision, 2026-11-15; not seen)."""
  kmf_id = data().bonus_kmf.get(card_id, {}).get("knightmareFrameId")
  if kmf_id is not None and add_kmf(act, kmf_id, created) == "key":
    entry["keyNum"] = 1


def add_kmf(act: Action, kmf_id: int, created: str) -> str | None:
  """Give a KMF: "key" (+1 core luminous, already owned), "new" (added with
  all its parts, the first by sortKey selected) or None (unknown KMF)."""
  gd = data()
  kmf = gd.kmfs.get(kmf_id)
  if kmf is None:
    return None
  owned = any(
    k["knightmareFrameId"] == kmf_id
    for k in act.list("userKnightmareFrameList")
  )
  if owned:
    row = act.find("userKnightmareFrameKeyList", kmf_id) or {
      "knightmareFrameId": kmf_id,
      "quantity": 0,
      "createdAt": created,
    }
    row["quantity"] += 1
    act.put("userKnightmareFrameKeyList", row)
    return "key"
  row = seed.user_kmf(kmf, created)
  row["isNew"] = True
  act.put("userKnightmareFrameList", row)
  own = sorted(gd.parts.get(kmf_id, []), key=lambda p: p.get("sortKey", 0))
  for i, part in enumerate(own):
    act.put(
      "userKnightmareFrameCustomizeList",
      seed.user_customize(part, row["userKnightmareFrameId"], created, i == 0),
    )
  return "new"


def give(act: Action, card_id: int, created: str) -> Json:
  """Add a pulled card: a new card row, or limit-break quantity for a
  duplicate, and its bonus KMF. Returns the animation entry."""
  card = data().cards[card_id]
  entry = card_entry(card_id)
  owned = any(c["cardId"] == card_id for c in act.list("userCardList"))
  if owned:
    row = act.find("userCardLimitBreakList", card_id) or {
      "cardId": card_id,
      "quantity": 0,
      "createdAt": created,
    }
    row["quantity"] += DUPLICATE_LIMIT_BREAK
    act.put("userCardLimitBreakList", row)
    entry["limitBreakNum"] = DUPLICATE_LIMIT_BREAK
    give_kmf(act, card_id, entry, created)
    return entry
  row = seed.user_card(card, created)
  row["isNew"] = True
  act.put("userCardList", row)
  if act.find("userCharaList", card["charaId"]) is None:
    act.put(
      "userCharaList",
      {
        "bookmarkCostume": False,
        "charaId": card["charaId"],
        "createdAt": created,
      },
    )
  costume = card.get("defaultCostumeId")
  if costume and act.find("userCostumeList", costume) is None:
    act.put("userCostumeList", {"costumeId": costume, "createdAt": created})
  entry["isNew"] = True
  give_kmf(act, card_id, entry, created)
  return entry


# The pull animation (Zero.Gacha.GachaEffectsData, GachaPieceData, verified
# in the game code): direction1 the background (1 low, 2 middle, 3 high),
# direction2 per card [start colour, final colour, chess piece] with the
# colours 1 black, 2 silver, 3 gold, 4 rainbow and the piece the pilot's
# attribute (PIECES), direction3 Lelouch's costume (1 uniform, 2 Zero),
# direction4 his voice (1 to 4). In all 100 captured cards the final colour
# was the rarity and the piece the attribute; 5 started a colour lower (a
# promotion). The values chosen here follow the captured ones (inferred).
PIECES = {
  "PAWN": 1,
  "KNIGHT": 2,
  "ROOK": 3,
  "BISHOP": 4,
  "QUEEN": 5,
  "KING": 6,
  "STAR": 7,
}
# Chance that a piece starts a colour lower and is promoted (5 of 100
# captured cards). Off: every piece starts in its rarity colour (your
# decision, 2026-11-15); 0.05 copies the real server.
PROMOTION_CHANCE = 0


def piece(entry: Json, rng: Random) -> list[int]:
  stars: int = entry["rarity"]
  start = stars
  if stars > 1 and rng.random() < PROMOTION_CHANCE:
    start = rng.randint(1, stars - 1)
  return [start, stars, PIECES.get(str(entry.get("attribute")), 1)]


def effects(entries: list[Json], rng: Random) -> Json:
  return {
    "direction1": rng.choice([1, 2]),
    "direction2": [piece(e, rng) for e in entries],
    "direction3": 2 if any(e["rarity"] == 4 for e in entries) else 1,
    "direction4": rng.choice([1, 2]),
  }


@action("gacha/draw")
def draw(act: Action, body: Body, rng: Random = RANDOM) -> None:
  schedule = schedule_of(body)
  body = as_json(body)
  kinds: list[Json] = schedule.get("gachaKindList", [])
  kind = next(
    (k for k in kinds if k["beanKind"] == body.get("gachaBeanKind")),
    None,
  )
  if kind is None:
    raise ActionError("エラー", "このスカウトは利用できません。")
  chosen = chosen_cards(act, schedule)
  if schedule["gachaType"] == "SELECTABLE" and not chosen:
    raise ActionError("エラー", "ピックアップパイロットを選択してください。")
  pay(act, kind)
  created = now()
  ids = draw_cards(schedule, kind, chosen, rng)
  entries = [give(act, card_id, created) for card_id in ids]
  points = act.find("userGachaPointList", schedule["id"]) or {
    "gachaScheduleId": schedule["id"],
    "point": 0,
    "createdAt": created,
  }
  points["point"] += len(ids)
  act.put("userGachaPointList", points)
  count = act.find("userGachaKindList", kind["gachaKindId"]) or {
    "gachaKindId": kind["gachaKindId"],
    "totalCount": 0,
    "stockCount": 0,
    "createdAt": created,
  }
  count.update(totalCount=count["totalCount"] + 1, gachaKind=kind)
  act.put("userGachaKindList", count)
  act.extra["gachaAnimation"] = {
    "effects": effects(entries, rng),
    "cardList": entries,
  }


@action("gacha/selectCard")
def select_card(act: Action, body: Body) -> None:
  """Choose the pick-up pilots of a selectable banner (gachaGroup.value of
  them, from its selectableCardList)."""
  schedule = schedule_of(body)
  ids: list[int] = json_list(as_json(body), "cardIds")
  if schedule["gachaType"] != "SELECTABLE":
    raise ActionError("エラー", "このスカウトは利用できません。")
  allowed: set[int] = {x["id"] for x in schedule["selectableCardList"]}
  wanted: int = json_obj(schedule, "gachaGroup").get("value", 0)
  if len(ids) != wanted or not set(ids) <= allowed:
    raise ActionError("エラー", "ピックアップパイロットを選び直してください。")
  group = schedule["gachaGroupId"]
  row = act.find("userGachaGroupList", group) or {
    "gachaGroupId": group,
    "count": 0,
    "paid": 0,
    "totalCount": 0,
    "dailyCount": 0,
    "weeklyCount": 0,
    "monthlyCount": 0,
    "recentGachaAt": "",
    "currentScheduleId": schedule["id"],
    "resetCount": 0,
    "createdAt": now(),
  }
  row["cardIds"] = list(ids)
  act.put("userGachaGroupList", row)


# Exchange ------------------------------------------------------------------


def give_reward(act: Action, code: str, times: int, created: str) -> None:
  """Give a reward code (ITEM_<itemId>_<n>, CARD_<cardId>_<n>,
  KMF_<kmfId>_<n>) times over. Pilots and KMFs as in a pull: a pilot owned
  already becomes limit-break quantity, a KMF owned already core luminous."""
  kind, _, rest = code.partition("_")
  target, _, num = rest.rpartition("_")
  count = int(num) * times
  if kind == "ITEM":
    row = act.find("userItemList", target) or {
      "itemId": target,
      "environmentId": "COMMON",
      "quantity": 0,
      "total": 0,
      "createdAt": created,
    }
    row["quantity"] += count
    act.put("userItemList", row)
  elif kind == "CARD" and int(target) in data().cards:
    for _ in range(count):
      give(act, int(target), created)
  elif kind == "KMF" and int(target) in data().kmfs:
    for _ in range(count):
      add_kmf(act, int(target), created)
  else:
    raise ActionError("エラー", "この商品は交換できません。")


@action("gacha/exchange")
def exchange(act: Action, body: Body) -> None:
  """Spend a banner's gacha points on an offer of gachaExchangeList
  ({gachaExchangeId, num}, verified in GachaShopPopupView.js); the reward
  goes to the present box. The answer holds the changed rows; the client
  shows its own result popup. The real answer was never captured."""
  gd = data()
  body = as_json(body)
  offer = next(
    (
      x
      for x in gd.exchange
      if x["gachaExchangeId"] == body.get("gachaExchangeId")
    ),
    None,
  )
  times = body.get("num") or 1
  if offer is None or not isinstance(times, int) or times < 1:
    raise ActionError("エラー", "この商品は交換できません。")
  schedule_id = int(offer["gachaScheduleIds"].split(",")[0])
  points = act.find("userGachaPointList", schedule_id)
  cost = offer["needGachaPoint"] * times
  if points is None or points["point"] < cost:
    raise ActionError("エラー", "交換ポイントが足りません。")
  points["point"] -= cost
  act.put("userGachaPointList", points)
  # The reward goes to the present box (your decision, 2026-11-15: that is
  # where the real game puts it).
  from offline_server import presents

  presents.add(act, offer["rewardCodes"], times, EXCHANGE_COMMENT)
