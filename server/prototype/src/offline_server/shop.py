"""The shop (docs/48-shop.md): the page ShopTop and the action shop/buy.

Read from the capture of 2026-12-02 (ShopTop and 36 purchases, verified) and
the saved master list shopList. The page carries the shops whose schedule is
open, with the weekly and monthly reset times; it also makes the account's
row of every item (userShopItemList: how often it was bought in the current
period). A purchase pays needNumber of needItemId (or paid Sakuradite), adds
the reward and answers the changed rows. Items and BGM (an item, BGM_<id>)
are added at once, as in the capture; pilots, KMFs and costumes go into the
present box (your decision, 2026-12-03: the capture does not show them).

Guesses: a shop is shown from its startDate until its closeDate; a weekly
shop's period starts on Monday 00:00 JST, a monthly one on the 1st; a count
from an earlier period starts again from 0 (the real page showed such a count
unchanged, the first purchase answered 1).
Not built: sets without a rewardCode (the genericId SKIP_QUEST), shops paid
with anything else than an item or paid Sakuradite.
"""

import calendar
from datetime import datetime, timedelta
from pathlib import Path

from offline_server import gacha, presents, rules
from offline_server.actions import Action, ActionError, action
from offline_server.store import JAPAN, now
from offline_server.wire import Body, Json, as_json

# The present box comment of a bought reward (made up).
PURCHASE_COMMENT = "ショップで購入した商品です。"
# Rewards that wait in the present box instead of being added at once.
PRESENT_CODES = ("CARD_", "KMF_", "ITEM_COSTUME_")

SHOPS: list[Json] = []


def configure(master: Path) -> None:
  """Load the shops from the master lists; none if the list is missing."""
  global SHOPS
  SHOPS = (
    rules.master_list(master, "shopList")
    if (master / "shopList.json").is_file()
    else []
  )


def enabled() -> bool:
  return bool(SHOPS)


def current() -> datetime:
  return datetime.fromisoformat(now()).astimezone(JAPAN)


def is_open(shop: Json, at: datetime) -> bool:
  schedule: Json = shop.get("schedule") or {}
  start = schedule.get("startDate")
  close = schedule.get("closeDate")
  return (not start or datetime.fromisoformat(start) <= at) and (
    not close or at < datetime.fromisoformat(close)
  )


def open_shops(at: datetime) -> list[Json]:
  return [s for s in SHOPS if is_open(s, at)]


def period_start(reset_type: str, at: datetime) -> datetime | None:
  """When the current period of a weekly or monthly shop began (guessed)."""
  day = at.replace(hour=0, minute=0, second=0, microsecond=0)
  if reset_type == "WEEKLY":
    return day - timedelta(days=day.weekday())
  if reset_type == "MONTHLY":
    return day.replace(day=1)
  return None


def reset_times(at: datetime) -> Json:
  """The end of this week (Sunday) and this month, 23:59:59 JST (verified:
  2026-12-06 and 2026-12-31 on Thursday 2026-12-03)."""
  last = at.replace(hour=23, minute=59, second=59, microsecond=0)
  month_end = last.replace(day=calendar.monthrange(at.year, at.month)[1])
  week_end = last + timedelta(days=6 - at.weekday())
  return {
    "weeklyShopResetAt": week_end.isoformat(),
    "monthlyShopResetAt": month_end.isoformat(),
  }


def page_fields(name: str) -> Json:
  """The fields of ShopTop besides its models."""
  if name != "ShopTop" or not SHOPS:
    return {}
  at = current()
  return {"shopList": open_shops(at), **reset_times(at)}


def user_row(old: Json | None, shop: Json, item: Json, at: datetime) -> Json:
  """The account's row of an item: new if missing (open unless the item has
  a condition), the count set back to 0 if it is from an earlier period."""
  row: Json = (
    dict(old)
    if old
    else {
      "shopItemId": item["id"],
      "num": 0,
      "opened": not item.get("openConditionGroupList"),
      "recentExchangedAt": at.isoformat(timespec="microseconds"),
      "createdAt": at.isoformat(timespec="microseconds"),
    }
  )
  start = period_start(shop["resetType"], at)
  if (
    start
    and not item.get("noResetFlag")
    and row["num"]
    and datetime.fromisoformat(row["recentExchangedAt"]) < start
  ):
    row["num"] = 0
  return row


def refresh(act: Action) -> None:
  """Make the rows of every item of the open shops, called when a page asks
  for userShopItemList (the real page does, verified: 412 rows)."""
  at = current()
  for shop in open_shops(at):
    for item in shop["shopItemList"]:
      old = act.find("userShopItemList", item["id"])
      row = user_row(old, shop, item, at)
      if row != old:
        act.put("userShopItemList", row)


def find_item(
  at: datetime, shop_id: object, item_id: object
) -> tuple[Json, Json]:
  for shop in open_shops(at):
    if shop["shopId"] == shop_id:
      for item in shop["shopItemList"]:
        if item["id"] == item_id:
          return shop, item
  raise ActionError("エラー", "この商品は購入できません。")


def reward_codes(item: Json) -> list[str]:
  """The reward codes of one purchase of an item."""
  kind: str = item["shopItemType"]
  generic = item.get("genericId")
  amount = item.get("num") or 1
  if kind == "SET" and item.get("rewardCode"):
    return str(item["rewardCode"]).split(",")
  if kind in ("ITEM", "CARD", "KMF") and generic:
    return [f"{kind}_{generic}_{amount}"]
  raise ActionError("エラー", "この商品は交換できません。")


def pay(act: Action, item: Json, num: int) -> None:
  cost = item["needNumber"] * num
  match item["consumeType"]:
    case "ITEM":
      kind: Json = {
        "needPointKind": "ITEM",
        "itemId": item["needItemId"],
        "needQuantity": cost,
      }
    case "PURCHASED_MONEY":
      kind = {"needPointKind": "PURCHASED_MONEY", "needQuantity": cost}
    case _:
      raise ActionError("エラー", "この商品は購入できません。")
  gacha.pay(act, kind, "交換に必要なアイテムが足りません。")


def deliver(act: Action, code: str, times: int, created: str) -> None:
  if code.startswith(PRESENT_CODES):
    presents.add(act, code, times, PURCHASE_COMMENT)
  else:
    gacha.give_reward(act, code, times, created)


@action("shop/buy")
def buy(act: Action, body: Body) -> None:
  """Buy an item {shopId, shopItemId, num}; the answer holds the changed
  userShopItemList row and the changed userItemList rows (verified)."""
  body = as_json(body)
  num = body.get("num")
  if not isinstance(num, int) or num < 1:
    raise ActionError("エラー", "この商品は購入できません。")
  at = current()
  shop, item = find_item(at, body.get("shopId"), body.get("shopItemId"))
  row = user_row(act.find("userShopItemList", item["id"]), shop, item, at)
  if not row["opened"]:
    raise ActionError("エラー", "交換条件を満たしていません。")
  limit = item.get("limitedNumber")
  if limit is not None and row["num"] + num > limit:
    raise ActionError("エラー", "交換上限に達しています。")
  codes = reward_codes(item)
  pay(act, item, num)
  created = now()
  for code in codes:
    deliver(act, code, num, created)
  row.update(num=row["num"] + num, recentExchangedAt=created)
  act.put("userShopItemList", row)
