"""Gacha (docs/43-gacha.md): banners on the gacha pages, pulls, pick-ups,
the rates popup.

Banners are the saved master list gachaScheduleList plus our own (house
banners in rules/gacha.toml); cards come from cardList. Rates without
captured data, the pick-up rate and the duplicate limit break are rules
(rules/gacha.toml). Pools and rates come from
[content] gacha, made by `cgls server gacha` from captured rates popups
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
    bonusCardIdList, each pick-up at the rules' pickup_rate (appmedia.jp),
  without any captured data: the inferred pool (inferred_pool),
  MONEY is paid from PRESENTED_MONEY, then EXTRA_MONEY, then MONEY,
  a new card's character and default costume are added if missing,
  the animation values (direction1, 3, 4) follow the captured ones; the
    pieces are the pilots' attributes and colours (verified), without
    promotions (the rules' promotion_chance, your decision).
Our own banners (rules): a test PICKUP banner with a limited pilot.
Exchange: gacha/exchange spends a banner's points on its offers.
Bonus KMFs: the captured ones (gacha.json bonusKmf), and the rules'
bonus_kmfs for pilots without one (their first part by sortKey: a guess).
The history (2026-11-19): each pull is kept (rules' history_size), shown by
the page GachaHistory and replayed by GET gacha/result/<id>.
The free daily pull and the stock pulls (2026-12-02, I-055): a banner with a
daily pull offers it instead of its single pull until it is drawn (resets
00:00 JST); a STOCK kind (the free event 10-pull, banner 1804) gives one pull
a day from its start, unused ones kept, up to its times (userGachaKindList
stockCount, verified on the capture of 2026-11-17).
"""

import json
import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import TypedDict

from loguru import logger

from offline_server import rules, seed
from offline_server.actions import RANDOM, Action, ActionError, Random, action
from offline_server.rules import DailyPull, HouseBanner
from offline_server.store import JAPAN, new_row_id, now
from offline_server.wire import Body, Json, as_json, json_list, json_obj

# Banners with a fixed rate-up instead of a choice: their rate-up pilots are
# bonusCardIdList (GachaTop.js shows them as the banner's pick-ups).
RATE_UP_TYPES = ("PICKUP", "NONSELECTABLE_STEPUP")
# The present box comment of an exchanged reward (made up).
EXCHANGE_COMMENT = "スカウト交換所での交換報酬です。"
FREE_FIRST = ["PRESENTED_MONEY", "EXTRA_MONEY", "MONEY"]
PAID: dict[str, list[str]] = {"PURCHASED_MONEY": ["MONEY"]}

# Card ids by rarity (1 to 4).
type Pool = dict[int, list[int]]
# (displayName, lotteryMap, {cardId: percent})
type Lottery = tuple[str, dict[str, int], dict[int, float]]


class Captured(TypedDict):
  """A banner's captured pool and rates (cgls server gacha)."""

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
      "gachaExchangeId": entry.id * 100 + i,
      "gachaScheduleIds": str(entry.id),
      "rewardCodes": reward,
      "needGachaPoint": points,
      "sortKey": i,
    }
    for i, (reward, points) in enumerate(entry.exchange, 1)
  ]


def web_alias(rel: str) -> str:
  """A web file path, with our own banners' images replaced by their
  template banner's (the client asks for e.g.
  image/gacha/title/attention_scout_<banner id>.webp)."""
  for entry in rules.current().gacha.house_banners:
    own, template = f"_{entry.id}.", f"_{entry.template}."
    if rel.startswith("image/gacha/") and own in rel:
      return rel.replace(own, template)
  return rel


def house_banner(entry: HouseBanner, schedules: dict[int, Json]) -> Json | None:
  """A PICKUP banner from a template banner, or None if it is missing."""
  template = schedules.get(entry.template)
  if template is None:
    return None
  banner_id = entry.id
  banner: Json = json.loads(json.dumps(template))
  banner.update(
    id=banner_id,
    gachaType="PICKUP",
    bonusCardIdList=list(entry.rate_up),
    displayCardIdList=list(entry.rate_up),
    displayOrder=0,
    gachaDescription=entry.description,
  )
  banner.setdefault("stillImageId", f"{entry.template}0")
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


def bonus_entry(kmf: Json, parts: list[Json]) -> Json:
  """The KMF fields of a card entry for a bonus KMF from the rules, like the
  captured ones: the KMF and its first part by sortKey (a guess)."""
  first = min(parts, key=lambda p: p.get("sortKey", 0))
  field: Json = first.get("field") or {}
  return {
    "knightmareFrameId": kmf["knightmareFrameId"],
    "knightmareFrameJpName": kmf["name"],
    "knightmareFrameEnName": kmf["enName"],
    "firstKnightmareFrameCustomizeId": first["knightmareFrameCustomizeId"],
    "firstKnightmareFrameCustomizeFieldId": first["fieldId"],
    "firstKnightmareFrameCustomizeFieldTypeNo": field.get("fieldTypeNo"),
  }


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
  house: list[HouseBanner] | None = None,
  bonus_kmfs: dict[int, int] | None = None,
) -> None:
  """Load banners and cards from the master lists, pools and rates from data
  (cgls server gacha; None: the inferred pool and the rates of the
  rules), our own banners and bonus KMFs from the rules unless given."""
  global DATA
  g = rules.current().gacha
  if house is None:
    house = g.house_banners
  if bonus_kmfs is None:
    bonus_kmfs = g.bonus_kmfs

  def load(name: str) -> list[Json]:
    return rules.master_list(master, name)

  cards: dict[int, Json] = {c["cardId"]: c for c in load("cardList")}
  schedules: dict[int, Json] = {s["id"]: s for s in load("gachaScheduleList")}
  limited: set[int] = set()
  exchange = load("gachaExchangeList")
  for entry in house:
    banner = house_banner(entry, schedules)
    if banner and all(c in cards for c in entry.rate_up):
      schedules[banner["id"]] = banner
      limited |= set(entry.rate_up)
      exchange += house_offers(entry)
  captured, standard_id, bonus = load_captured(data, cards)
  parts: dict[int, list[Json]] = {}
  for part in load("knightmareFrameCustomizeList"):
    parts.setdefault(part["knightmareFrameId"], []).append(part)
  kmfs: dict[int, Json] = {
    k["knightmareFrameId"]: k for k in load("knightmareFrameList")
  }
  for card_id, kmf_id in bonus_kmfs.items():
    if card_id not in bonus and kmf_id in kmfs and parts.get(kmf_id):
      bonus[card_id] = bonus_entry(kmfs[kmf_id], parts[kmf_id])
  standard = captured.get(standard_id) if standard_id is not None else None
  DATA = GachaData(
    cards=cards,
    charas={c["charaId"]: c for c in load("charaList")},
    schedules=schedules,
    exchange=exchange,
    kmfs=kmfs,
    items={i["itemId"]: i for i in load("itemList")},
    parts=parts,
    bonus_kmf=bonus,
    captured=captured,
    standard=standard["pool"]
    if standard
    else inferred_pool(cards, schedules, limited),
    rates=standard["lotteries"]
    if standard
    else [g.rates.normal.wire(), g.rates.guaranteed.wire()],
  )


# Pages ---------------------------------------------------------------------


def page_fields(
  name: str, rows: Callable[[str], list[Json]], game_user: Json
) -> Json:
  """Fields the gacha pages carry besides their models; rows(model) loads
  the account's rows."""
  if DATA is not None and name == "GachaHistory":
    entries = history_entries(rows("gachaHistoryList"))
    return {"gachaHistoryList": entries, "gachaHistoryCount": len(entries)}
  if DATA is None or name not in ("GachaTop", "GachaResult"):
    return {}
  out: Json = {
    "gachaScheduleList": [
      offered(s, game_user) for s in DATA.schedules.values()
    ],
    "userGachaGroupList": rows("userGachaGroupList"),
  }
  if name == "GachaTop":
    out["gachaExchangeList"] = DATA.exchange
  return out


# Pull kinds per account ----------------------------------------------------


def today() -> date:
  """Today in Japan: every reset is at 00:00 JST (your statement,
  2026-12-02)."""
  return datetime.fromisoformat(now()).astimezone(JAPAN).date()


def daily_entry(schedule_id: int) -> DailyPull | None:
  return next(
    (d for d in rules.current().gacha.daily_pulls if d.banner == schedule_id),
    None,
  )


def daily_kind(entry: DailyPull) -> Json:
  """The daily pull's kind, in the form captured on banner 1001."""
  return {
    "gachaKindId": entry.kind_id,
    "gachaScheduleId": entry.banner,
    "beanKind": "DAILY",
    "name": entry.name,
    "needPointKind": "FREE",
    "needQuantity": 0,
    "groupId": entry.group_id,
    "orderNum": 1,
    "type": "DAILY",
    "times": 1,
    "enable": True,
  }


def all_kinds(schedule: Json) -> list[Json]:
  """Every pull kind a banner has, the daily pull included."""
  entry = daily_entry(schedule["id"])
  return schedule.get("gachaKindList", []) + (
    [daily_kind(entry)] if entry else []
  )


def daily_used(game_user: Json) -> bool:
  """Whether the daily pull was drawn today: the real server keeps its time
  in gameUser.freeGachaAt (verified, equal to the pull's time in the captures
  of 2026-11-17 and 2026-12-02)."""
  last = game_user.get("freeGachaAt")
  return bool(last) and (
    datetime.fromisoformat(last).astimezone(JAPAN).date() >= today()
  )


def offered(schedule: Json, game_user: Json) -> Json:
  """The banner as the account sees it: an unused daily pull replaces the
  single pull, as on banner 1001 in the capture of 2026-11-17 (verified: the
  kinds were DAILY and RARE10 before the daily pull, RARE and RARE10 after)."""
  entry = daily_entry(schedule["id"])
  if entry is None or daily_used(game_user):
    return schedule
  kinds = [k for k in schedule["gachaKindList"] if k["beanKind"] != "RARE"]
  return {**schedule, "gachaKindList": [daily_kind(entry), *kinds]}


def stock_given(kind: Json) -> int:
  """Pulls a STOCK kind has given out by today: one a day from its start
  day, at most `times` (verified: 6 on the sixth day of banner 1804, 2026-11-12
  to 17; that it grows at 00:00 JST and stays after the end date is
  inferred)."""
  start = datetime.fromisoformat(kind["startAt"]).astimezone(JAPAN).date()
  return max(0, min(kind["times"], (today() - start).days + 1))


def stock_row(act: Action, kind: Json) -> Json:
  """A STOCK kind's row of the account, brought up to today."""
  row = act.find("userGachaKindList", kind["gachaKindId"]) or {
    "gachaKindId": kind["gachaKindId"],
    "totalCount": 0,
    "stockCount": 0,
    "createdAt": now(),
  }
  given = stock_given(kind)
  if row["stockCount"] != given or row.get("gachaKind") != kind:
    row.update(stockCount=given, gachaKind=kind)
    act.put("userGachaKindList", row)
  return row


def refresh(act: Action) -> None:
  """Bring the rows of the STOCK kinds up to today; the client greys the
  button unless stockCount is above totalCount (GachaBtnView.js, verified)."""
  if DATA is None:
    return
  for schedule in DATA.schedules.values():
    for kind in schedule.get("gachaKindList", []):
      if kind.get("type") == "STOCK" and stock_given(kind):
        stock_row(act, kind)


def check_available(act: Action, schedule: Json, kind: Json) -> None:
  """Stop a STOCK pull with none left and a daily pull drawn today."""
  if kind.get("type") == "STOCK":
    row = stock_row(act, kind)
    if row["stockCount"] <= row["totalCount"]:
      left = kind["times"] - row["totalCount"]
      raise ActionError(
        "エラー", f"本日は利用済みです。期間中の残り回数は{left}回になります。"
      )
  if kind["beanKind"] == "DAILY" and daily_used(act.get("gameUser") or {}):
    raise ActionError("エラー", "本日は利用済みです。")


def use_daily(act: Action, kind: Json, created: str) -> None:
  """Note the daily pull's time in gameUser.freeGachaAt; the answer carries
  the changed gameUser, as the real one does (verified)."""
  if kind["beanKind"] == "DAILY":
    act.update("gameUser", freeGachaAt=created)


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
    return [rules.current().gacha.rates.four_stars.wire()]
  return data().rates


def lotteries(
  schedule: Json, chosen: Iterable[int], kind: Json | None = None
) -> list[Lottery]:
  """[(displayName, lotteryMap, {cardId: percent})] for a banner."""
  pool = banner_pool(schedule)
  ups = [c for c in pick_ups(schedule, chosen) if c in pool.get(4, [])]
  captured = data().captured.get(schedule["id"])
  rate = captured["pickupRate"] if captured else None
  g = rules.current().gacha
  share = (rate or g.pickup_rate) / g.normal_four_stars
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


def pay(
  act: Action,
  kind: Json,
  shortage: str = "スカウトに必要なアイテムが足りません。",
) -> None:
  """Take a pull kind's cost (the shop pays through here too); shortage is
  the popup text when the account cannot afford it."""
  cost = kind["needQuantity"]
  point = kind["needPointKind"]
  if point == "ITEM":
    sources: list[str] = [kind["itemId"]]
  else:
    sources = PAID.get(point, FREE_FIRST)
  rows = [act.find("userItemList", i) for i in sources]
  if sum(r["quantity"] for r in rows if r) < cost:
    raise ActionError("エラー", shortage)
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


def note_collection(act: Action, kmf_id: int, created: str) -> None:
  """The archive entry of a KMF the account has now, new on first sight."""
  if act.find("userKnightmareFrameCollectionList", kmf_id) is None:
    act.put(
      "userKnightmareFrameCollectionList",
      {"knightmareFrameId": kmf_id, "isArchiveNew": True, "createdAt": created},
    )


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
  note_collection(act, kmf_id, created)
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
    limit_break = rules.current().gacha.duplicate_limit_break
    row["quantity"] += limit_break
    act.put("userCardLimitBreakList", row)
    entry["limitBreakNum"] = limit_break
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


def piece(entry: Json, rng: Random) -> list[int]:
  stars: int = entry["rarity"]
  start = stars
  if stars > 1 and rng.random() < rules.current().gacha.promotion_chance:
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
  bean = body.get("gachaBeanKind")
  kind = next((k for k in all_kinds(schedule) if k["beanKind"] == bean), None)
  if kind is None:
    raise ActionError("エラー", "このスカウトは利用できません。")
  chosen = chosen_cards(act, schedule)
  if schedule["gachaType"] == "SELECTABLE" and not chosen:
    raise ActionError("エラー", "ピックアップパイロットを選択してください。")
  check_available(act, schedule, kind)
  pay(act, kind)
  created = now()
  use_daily(act, kind, created)
  ids = draw_cards(schedule, kind, chosen, rng)
  entries = [give(act, card_id, created) for card_id in ids]
  # Points only where they can be spent: the captured pulls on banners
  # without exchange offers (1004, 1005, 1804) answered no points row
  # (verified 2026-12-07 on 12 pulls; 1005 seen only once).
  schedule_key = str(schedule["id"])
  if any(
    schedule_key in str(x["gachaScheduleIds"]).split(",")
    for x in data().exchange
  ):
    points = act.find("userGachaPointList", schedule["id"]) or {
      "gachaScheduleId": schedule["id"],
      "point": 0,
      "createdAt": created,
    }
    points["point"] += len(ids)
    act.put("userGachaPointList", points)
  # Only limited kinds (DAILY, STOCK) are counted: the real server answered
  # a userGachaKindList row for those pulls only (verified 2026-12-07), and
  # the client reads the counts of STOCK kinds only.
  if kind.get("type"):
    count = act.find("userGachaKindList", kind["gachaKindId"]) or {
      "gachaKindId": kind["gachaKindId"],
      "totalCount": 0,
      "stockCount": 0,
      "createdAt": created,
    }
    count.update(totalCount=count["totalCount"] + 1, gachaKind=kind)
    act.put("userGachaKindList", count)
  # One per pulled pilot (a guess: the real count of a ten-pull is unknown).
  act.count("GACHA_COUNT", len(ids))
  fx = effects(entries, rng)
  record_history(act, schedule["id"], kind["beanKind"], created, entries, fx)
  # For I-040: ties a client crash in the piece animation to the pull.
  logger.info(
    "gacha animation: banner {} dir1={} dir3={} dir4={} cards {}",
    schedule["id"],
    fx["direction1"],
    fx["direction3"],
    fx["direction4"],
    " ".join(
      f"{e['cardId']}:{p[0]}>{p[1]}/{p[2]}"
      for e, p in zip(entries, fx["direction2"], strict=True)
    ),
  )
  act.extra["gachaAnimation"] = {"effects": fx, "cardList": entries}


# The history ---------------------------------------------------------------

# reverseCreatedAt is Long.MAX_VALUE minus the pull's time in seconds since
# 1970 (verified on five entries of the capture of 2026-11-16).
LONG_MAX = 2**63 - 1


def history_limit() -> int:
  return rules.current().gacha.history_size


def record_history(
  act: Action,
  schedule_id: int,
  bean_kind: str,
  created: str,
  entries: list[Json],
  fx: Json,
) -> None:
  """Keep a pull for the history screen, and the newest history_size ones.
  Only the card ids and the animation values are stored: the cards are made
  again from the game's lists when the pull is shown (inferred: the real
  history replays the same entries)."""
  pull_id = new_row_id()
  act.put(
    "gachaHistoryList",
    {
      "id": pull_id,
      "gachaScheduleId": schedule_id,
      "gachaBeanKind": bean_kind,
      "bonusTimeFlg": False,
      "createdAt": created,
      "reverseCreatedAt": LONG_MAX
      - int(datetime.fromisoformat(created).timestamp()),
      "cardIds": [e["cardId"] for e in entries],
      "effects": fx,
    },
  )
  # ULIDs sort by time, so the oldest ids come first.
  ids = sorted(str(r["id"]) for r in act.list("gachaHistoryList"))
  for old in ids[: max(0, len(ids) - history_limit())]:
    act.delete("gachaHistoryList", old)


def history_entries(stored: list[Json]) -> list[Json]:
  """The history page's list, newest first. The real entries carry the whole
  banner; the client reads only its id, banner image and pull kinds
  (GachaHistoryPopupView.js and its template, verified), so only those are
  sent: the page stays small with a long history. Pulls of a banner or pull
  kind our data no longer has are left out, the client cannot show them."""
  gd = data()
  out: list[Json] = []
  for row in sorted(stored, key=lambda r: str(r["id"]), reverse=True):
    schedule = gd.schedules.get(row["gachaScheduleId"])
    if schedule is None or not any(
      k["beanKind"] == row["gachaBeanKind"] for k in all_kinds(schedule)
    ):
      continue
    banner = {"id": schedule["id"], "gachaKindList": all_kinds(schedule)}
    if "overrideGachaBannerId" in schedule:
      banner["overrideGachaBannerId"] = schedule["overrideGachaBannerId"]
    out.append(
      {
        "id": row["id"],
        "gachaScheduleId": row["gachaScheduleId"],
        "gachaSchedule": banner,
        "gachaBeanKind": row["gachaBeanKind"],
        "bonusTimeFlg": row["bonusTimeFlg"],
        "createdAt": row["createdAt"],
        "reverseCreatedAt": row["reverseCreatedAt"],
      }
    )
  return out


def result(stored: list[Json], pull_id: str) -> Json:
  """GET gacha/result/<id>: one past pull as the animation answer."""
  row = next((r for r in stored if r["id"] == pull_id), None)
  if row is None:
    raise ActionError("エラー", "スカウト履歴が見つかりません。")
  gd = data()
  return {
    "gachaAnimation": {
      "effects": row["effects"],
      "cardList": [card_entry(c) for c in row["cardIds"] if c in gd.cards],
    }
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
  if kind == "ITEM" and target.startswith("COSTUME_"):
    # A costume item is the costume itself: it has no item row (the item
    # list marks it INVISIBLE).
    costume = int(target.removeprefix("COSTUME_"))
    if act.find("userCostumeList", costume) is None:
      act.put("userCostumeList", {"costumeId": costume, "createdAt": created})
  elif kind == "ITEM":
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
