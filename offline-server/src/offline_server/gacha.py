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
first lottery and one from the second (banner notes). From the pull captures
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
import random
from pathlib import Path

from offline_server import seed
from offline_server.actions import ActionError, action
from offline_server.store import now

# Rates in per mille, as the popup's lotteryMap (the captured values; used
# when a banner has no captured rates of its own).
NORMAL = {
  "displayName": "通常",
  "lotteryMap": {"CARD_4": 30, "CARD_3": 150, "CARD_2": 400, "CARD_1": 420},
}
GUARANTEED = {
  "displayName": "★3以上確定時",
  "lotteryMap": {"CARD_4": 30, "CARD_3": 970},
}
FOUR_STARS = {"displayName": "通常", "lotteryMap": {"CARD_4": 1000}}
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
PAID = {"PURCHASED_MONEY": ["MONEY"]}

# Our own banners, not from the game: a PICKUP banner per entry, copied from
# an existing banner (template: its look, art and costs) with new ids. Its
# rate-up pilots should be limited, i.e. not in the standard pool, so only
# this banner gives them (your decision, 2026-11-15).
HOUSE_BANNERS = [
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

DATA = None


def house_offers(entry):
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


def web_alias(rel):
  """A web file path, with our own banners' images replaced by their
  template banner's (the client asks for e.g.
  image/gacha/title/attention_scout_<banner id>.webp)."""
  for entry in HOUSE_BANNERS:
    own, template = f"_{entry['id']}.", f"_{entry['template']}."
    if rel.startswith("image/gacha/") and own in rel:
      return rel.replace(own, template)
  return rel


def house_banner(entry, schedules):
  """A PICKUP banner from a template banner, or None if it is missing."""
  template = schedules.get(entry["template"])
  if template is None:
    return None
  banner_id = entry["id"]
  banner = json.loads(json.dumps(template))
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


def inferred_pool(cards, schedules, limited):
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
  listed = {
    x["id"]
    for s in schedules.values()
    for x in s.get("selectableCardList") or []
  }
  pool[4] = sorted(listed & set(cards) - limited)
  return pool


def load_captured(path, cards):
  """Captured pools and rates by banner id, the standard banner's id, and
  the pilots' bonus KMFs (cardId: the KMF fields of a card entry)."""
  if path is None or not Path(path).is_file():
    return {}, None, {}
  raw = json.loads(Path(path).read_text(encoding="utf-8"))
  banners = {
    int(k): {
      "pool": {
        int(r): [c for c in ids if c in cards] for r, ids in v["pool"].items()
      },
      "lotteries": v["lotteries"],
      "pickupRate": v.get("pickupRate"),
    }
    for k, v in raw["banners"].items()
  }
  bonus = {int(k): v for k, v in (raw.get("bonusKmf") or {}).items()}
  return banners, raw.get("standard"), bonus


def configure(master, data=None, house=HOUSE_BANNERS):
  """Load banners and cards from the master lists, pools and rates from data
  (cgls server gacha-data; None: the inferred pool and the fixed rates)."""
  global DATA

  def load(name):
    return json.loads((Path(master) / f"{name}.json").read_text("utf-8"))

  cards = {c["cardId"]: c for c in load("cardList")}
  schedules = {s["id"]: s for s in load("gachaScheduleList")}
  limited = set()
  exchange = load("gachaExchangeList")
  for entry in house:
    banner = house_banner(entry, schedules)
    if banner and all(c in cards for c in entry["rateUp"]):
      schedules[banner["id"]] = banner
      limited |= set(entry["rateUp"])
      exchange += house_offers(entry)
  captured, standard_id, bonus = load_captured(data, cards)
  parts = {}
  for part in load("knightmareFrameCustomizeList"):
    parts.setdefault(part["knightmareFrameId"], []).append(part)
  standard = captured.get(standard_id)
  DATA = {
    "cards": cards,
    "charas": {c["charaId"]: c for c in load("charaList")},
    "schedules": schedules,
    "exchange": exchange,
    "kmfs": {k["knightmareFrameId"]: k for k in load("knightmareFrameList")},
    "items": {i["itemId"]: i for i in load("itemList")},
    "parts": parts,
    "bonusKmf": bonus,
    "captured": captured,
    "standard": standard["pool"]
    if standard
    else inferred_pool(cards, schedules, limited),
    "rates": standard["lotteries"] if standard else [NORMAL, GUARANTEED],
  }


# Pages ---------------------------------------------------------------------


def page_fields(name, rows):
  """Fields the gacha pages carry besides their models; rows(model) loads
  the account's rows."""
  if DATA is None or name not in ("GachaTop", "GachaResult"):
    return {}
  out = {
    "gachaScheduleList": list(DATA["schedules"].values()),
    "userGachaGroupList": rows("userGachaGroupList"),
  }
  if name == "GachaTop":
    out["gachaExchangeList"] = DATA["exchange"]
  return out


# Lotteries -----------------------------------------------------------------


def banner_pool(schedule):
  """Card ids by rarity (1 to 4) a banner gives."""
  captured = DATA["captured"].get(schedule["id"])
  source = captured["pool"] if captured else DATA["standard"]
  pool = {r: list(ids) for r, ids in source.items()}
  if schedule["gachaType"] == "SELECTABLE" and not captured:
    pool[4] = [
      x["id"]
      for x in schedule["selectableCardList"]
      if x["id"] in DATA["cards"]
    ]
  if schedule["gachaType"] in RATE_UP_TYPES:
    rate_up = [
      c for c in schedule.get("bonusCardIdList") or [] if c in DATA["cards"]
    ]
    pool[4] = sorted(set(pool.get(4, [])) | set(rate_up))
  return pool


def pick_ups(schedule, chosen):
  if schedule["gachaType"] == "SELECTABLE":
    return list(chosen)
  if schedule["gachaType"] in RATE_UP_TYPES:
    return list(schedule.get("bonusCardIdList") or [])
  return []


def banner_rates(schedule, kind=None):
  captured = DATA["captured"].get(schedule["id"])
  if captured:
    return captured["lotteries"]
  kinds = [kind] if kind else schedule.get("gachaKindList", [])
  if kinds and all("RANK_4" in (k.get("itemId") or "") for k in kinds):
    return [FOUR_STARS]
  return DATA["rates"]


def lotteries(schedule, chosen, kind=None):
  """[(displayName, lotteryMap, {cardId: percent})] for a banner."""
  pool = banner_pool(schedule)
  ups = [c for c in pick_ups(schedule, chosen) if c in pool.get(4, [])]
  captured = DATA["captured"].get(schedule["id"]) or {}
  share = (captured.get("pickupRate") or PICKUP_RATE) / NORMAL_FOUR_STARS
  share = min(share, 1 / len(ups)) if ups else 0
  out = []
  for lottery in banner_rates(schedule, kind):
    rates = {}
    for key, per_mille in lottery["lotteryMap"].items():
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
    out.append((lottery["displayName"], lottery["lotteryMap"], rates))
  return out


def draw_cards(schedule, kind, chosen, rng):
  """A 10-pull draws nine cards from the first lottery and the last from the
  second (the banner notes); other pulls use the first."""
  times = 10 if kind["beanKind"].endswith("10") else 1
  lots = lotteries(schedule, chosen, kind)
  out = []
  for i in range(times):
    _, _, rates = lots[1] if i == 9 and len(lots) > 1 else lots[0]
    out.append(rng.choices(list(rates), weights=list(rates.values()))[0])
  return out


def truncated(percent):
  """A rate as the real server writes it: cut after the fifth decimal, always
  five decimals ("0.75000")."""
  return f"{math.floor(percent * 100000) / 100000:.5f}"


def card_entry(card_id):
  card = DATA["cards"][card_id]
  chara = DATA["charas"].get(card["charaId"], {})
  return {
    "cardId": card_id,
    "heroFlag": card.get("heroFlag", False),
    "rarity": card["rarity"]["rarityNum"],
    "jpName": chara.get("fullName", ""),
    "enName": chara.get("enFullName", ""),
    "title": card.get("name", ""),
    "attribute": card.get("attribute"),
    **DATA["bonusKmf"].get(card_id, {}),
  }


def schedule_of(body):
  if DATA is None:
    raise ActionError("エラー", "スカウトは準備中です。")
  body = body if isinstance(body, dict) else {}
  schedule = DATA["schedules"].get(body.get("gachaScheduleId"))
  if schedule is None:
    raise ActionError("エラー", "このスカウトは利用できません。")
  return schedule


def chosen_cards(act, schedule):
  group = schedule.get("gachaGroupId")
  row = act.find("userGachaGroupList", group) if group else None
  return (row or {}).get("cardIds") or []


@action("gacha/probability")
def probability(act, body):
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


def pay(act, kind):
  cost = kind["needQuantity"]
  point = kind["needPointKind"]
  if point == "ITEM":
    sources = [kind["itemId"]]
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


def give_kmf(act, card_id, entry, created):
  """The pulled pilot's bonus KMF, if it brings one: a KMF the account owns
  becomes +1 core luminous (its userKnightmareFrameKeyList row; keyNum in the
  entry, verified); a new one is added with all its parts, the first
  selected, like a new pilot (your decision, 2026-11-15; not seen)."""
  kmf_id = DATA["bonusKmf"].get(card_id, {}).get("knightmareFrameId")
  if kmf_id is not None and add_kmf(act, kmf_id, created) == "key":
    entry["keyNum"] = 1


def add_kmf(act, kmf_id, created):
  """Give a KMF: "key" (+1 core luminous, already owned), "new" (added with
  all its parts, the first by sortKey selected) or None (unknown KMF)."""
  kmf = DATA["kmfs"].get(kmf_id)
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
  own = sorted(DATA["parts"].get(kmf_id, []), key=lambda p: p.get("sortKey", 0))
  for i, part in enumerate(own):
    act.put(
      "userKnightmareFrameCustomizeList",
      seed.user_customize(part, row["userKnightmareFrameId"], created, i == 0),
    )
  return "new"


def give(act, card_id, created):
  """Add a pulled card: a new card row, or limit-break quantity for a
  duplicate, and its bonus KMF. Returns the animation entry."""
  card = DATA["cards"][card_id]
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


def piece(entry, rng):
  stars = entry["rarity"]
  start = stars
  if stars > 1 and rng.random() < PROMOTION_CHANCE:
    start = rng.randint(1, stars - 1)
  return [start, stars, PIECES.get(entry.get("attribute"), 1)]


def effects(entries, rng):
  return {
    "direction1": rng.choice([1, 2]),
    "direction2": [piece(e, rng) for e in entries],
    "direction3": 2 if any(e["rarity"] == 4 for e in entries) else 1,
    "direction4": rng.choice([1, 2]),
  }


@action("gacha/draw")
def draw(act, body, rng=random):
  schedule = schedule_of(body)
  kind = next(
    (
      k
      for k in schedule.get("gachaKindList", [])
      if k["beanKind"] == body.get("gachaBeanKind")
    ),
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
def select_card(act, body):
  """Choose the pick-up pilots of a selectable banner (gachaGroup.value of
  them, from its selectableCardList)."""
  schedule = schedule_of(body)
  ids = body.get("cardIds") or []
  if schedule["gachaType"] != "SELECTABLE":
    raise ActionError("エラー", "このスカウトは利用できません。")
  allowed = {x["id"] for x in schedule["selectableCardList"]}
  wanted = (schedule.get("gachaGroup") or {}).get("value", 0)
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


def give_reward(act, code, times, created):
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
  elif kind == "CARD" and int(target) in DATA["cards"]:
    for _ in range(count):
      give(act, int(target), created)
  elif kind == "KMF" and int(target) in DATA["kmfs"]:
    for _ in range(count):
      add_kmf(act, int(target), created)
  else:
    raise ActionError("エラー", "この商品は交換できません。")


@action("gacha/exchange")
def exchange(act, body):
  """Spend a banner's gacha points on an offer of gachaExchangeList
  ({gachaExchangeId, num}, verified in GachaShopPopupView.js); the reward
  goes to the present box. The answer holds the changed rows; the client
  shows its own result popup. The real answer was never captured."""
  if DATA is None:
    raise ActionError("エラー", "スカウトは準備中です。")
  body = body if isinstance(body, dict) else {}
  offer = next(
    (
      x
      for x in DATA["exchange"]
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
