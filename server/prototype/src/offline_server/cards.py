"""Pilot enforcement (docs/50-cards.md): the actions of the compose screen
and the favorite flag.

Read from the web app code (ComposePilot.js and its views) and the captures
of 2026-12-06 (experience, revision, limit break, rocket conversion and
costumes, verified; the trust action is not captured). An
answer holds the changed userCardList row and the changed userItemList rows,
plus `enforceResult` for the experience, trust and feature actions.

Experience: the items add experience to the pilot (rules/cards.toml); levels
and stats come from training.py, the game's own formulas. A revision takes its
cost from the card's revisionGroup and adds its boosts through the same
formulas, and its MASTER_LEVEL_EXP boost raises the pilot's attribute rank.
Limit break takes the pilot's own limit break items (UNIQUE) or the common
item of its rarity (COMMON) and gold; a feature takes its cardFeatureItem.

Guesses: the answer is always GOOD (the experience answers always were);
trust follows the game's own trust screen (not captured); the attribute rank
needs of the ranks nobody saw (rules/cards.toml); the limit break and
feature answers carry the same rows as the others.

Also here: card/disassemble/limitBreak (the item screen's conversion of a
pilot's own limit break items into medals) and the costume actions of
pilots (dress up, bookmark), read from the capture of 2026-12-06.
"""

from pathlib import Path

from offline_server import challenges, rules, training
from offline_server.actions import Action, ActionError, action
from offline_server.store import now
from offline_server.wire import Body, Json, as_json, json_list, json_obj

GOLD = "GOLD"
GOOD = "GOOD"
MISSING_PILOT = "パイロットが見つかりません。"
# The costumes of the master list costumeList by id.
COSTUMES: dict[int, Json] = {}


def configure(master: Path) -> None:
  """Load the costumes from the master lists; none if the list is missing."""
  COSTUMES.clear()
  if (master / "costumeList.json").is_file():
    COSTUMES.update(
      {c["costumeId"]: c for c in rules.master_list(master, "costumeList")}
    )


def pilot(act: Action, body: Body) -> tuple[Json, Json, Json]:
  """The request, the account's card row it names and the card's master."""
  request = as_json(body)
  user_card_id = request.get("userCardId")
  row = (
    act.find("userCardList", user_card_id)
    if isinstance(user_card_id, str)
    else None
  )
  card = training.data().cards.get(row["cardId"]) if row else None
  if row is None or card is None:
    raise ActionError("エラー", MISSING_PILOT)
  return request, row, card


def counts(used: object, allowed: set[str]) -> dict[str, int]:
  """The items of a request's useItem, each with a count of at least 1."""
  chosen = {
    item: count
    for item, count in as_json(used).items()
    if isinstance(count, int) and count > 0
  }
  if not chosen or not set(chosen) <= allowed:
    raise ActionError("エラー", "使用するアイテムを選択してください。")
  return chosen


def pay(act: Action, costs: dict[str, int]) -> None:
  """Take the items (and gold) of a cost; the popup says which one is short."""
  for item_id, quantity in costs.items():
    if quantity:
      training.change_item(act, item_id, -quantity)


def finish(act: Action, row: Json, enforce_result: bool) -> None:
  act.put("userCardList", row)
  if enforce_result:
    act.extra["enforceResult"] = GOOD


# Experience and trust ------------------------------------------------------


@action("card/enforce/experience")
def enforce_experience(act: Action, body: Body) -> None:
  """Spend experience items {userCardId, useItem: {item: count}}."""
  request, row, card = pilot(act, body)
  experience = rules.current().cards.experience_items
  used = counts(request.get("useItem"), set(experience))
  cap: int = card["rarity"]["maxCardLevelList"][row["lbCount"]]
  if row["level"] >= cap:
    raise ActionError("エラー", "これ以上レベルを上げられません。")
  pay(act, used)
  gained = sum(experience[item] * count for item, count in used.items())
  finish(act, training.gain_exp(row, card, gained), True)
  challenges.update(act, {})


@action("card/enforce/bonds")
def enforce_bonds(act: Action, body: Body) -> None:
  """Spend trust items {userCardId, useItem: {item: count}}: the points
  fill the pilot's trust rank by rank (the game's own table) up to its
  rarity's most, and only the items needed are taken."""
  request, row, card = pilot(act, body)
  trust = rules.current().cards
  count = counts(request.get("useItem"), {trust.trust_item})[trust.trust_item]
  needs = trust.trust_rank_points
  top: int = min(card["rarity"]["maxBondsLevel"], len(needs) + 1)
  rank: int = max(row["bondsLevel"], 1)
  if rank >= top:
    raise ActionError("エラー", "これ以上信頼度を上げられません。")
  missing = sum(needs[rank - 1 : top - 1]) - row["bondsPoint"]
  used = min(count, -(-missing // trust.trust_points_per_item))
  points: int = row["bondsPoint"] + used * trust.trust_points_per_item
  while rank < top and points >= needs[rank - 1]:
    points -= needs[rank - 1]
    rank += 1
  pay(act, {trust.trust_item: used})
  finish(
    act,
    {**row, "bondsLevel": rank, "bondsPoint": 0 if rank >= top else points},
    True,
  )
  challenges.update(act, {})


# Limit break and features --------------------------------------------------


@action("card/enforce/limitBreak")
def enforce_limit_break(act: Action, body: Body) -> None:
  """One limit break {userCardId, limitBreakType: UNIQUE | COMMON}: it raises
  the level the pilot can reach."""
  request, row, card = pilot(act, body)
  rarity: Json = card["rarity"]
  step: int = row["lbCount"]
  if step >= rarity["maxLbCount"]:
    raise ActionError("エラー", "これ以上限界突破できません。")
  match request.get("limitBreakType"):
    case "UNIQUE":
      own = act.find("userCardLimitBreakList", row["cardId"])
      need: int = rarity["useUniqueLimitBreakNumList"][step]
      if own is None or own["quantity"] < need:
        raise ActionError("エラー", "限界突破に必要なアイテムが足りません。")
      act.put(
        "userCardLimitBreakList", {**own, "quantity": own["quantity"] - need}
      )
    case "COMMON":
      item, needs = next(iter(rarity["useCommonLimitBreakItemMap"].items()))
      pay(act, {item: needs[step]})
    case _:
      raise ActionError(
        "エラー", "限界突破に使用するアイテムを選択してください。"
      )
  pay(act, {GOLD: rarity["neededGoldLimitBreakList"][step]})
  finish(act, {**row, "lbCount": step + 1}, False)
  challenges.update(act, {"CARD_LIMIT_BREAK_TIMES_COUNT": 1})


@action("card/enforce/feature")
def enforce_feature(act: Action, body: Body) -> None:
  """Unlock a pilot feature {userCardId, cardFeatureId} for its cardFeatureItem."""
  request, row, card = pilot(act, body)
  feature = next(
    (
      f
      for f in card["cardFeatureList"]
      if f["cardFeatureId"] == request.get("cardFeatureId")
    ),
    None,
  )
  if (
    feature is None or feature["cardFeatureId"] in row["unlockedFeatureIdList"]
  ):
    raise ActionError("エラー", "このフィーチャーは解放できません。")
  cost: Json = feature["cardFeatureItem"]
  pay(
    act,
    {GOLD: cost["needGold"], **item_costs(cost, "needItemId", "needQuantity")},
  )
  unlocked = [*row["unlockedFeatureIdList"], feature["cardFeatureId"]]
  finish(act, {**row, "unlockedFeatureIdList": unlocked}, True)


# Revision ------------------------------------------------------------------


def item_costs(step: Json, item_key: str, quantity_key: str) -> dict[str, int]:
  """The items a step of a revision or feature takes (up to three)."""
  return {
    step[f"{item_key}{i}"]: step[f"{quantity_key}{i}"]
    for i in range(1, 4)
    if step.get(f"{item_key}{i}")
  }


def master_exp(step: Json) -> int:
  """The attribute rank experience a revision step adds."""
  return sum(
    int(step[f"boostValue{i}"])
    for i in range(1, 4)
    if step.get(f"boostCode{i}") == "MASTER_LEVEL_EXP"
  )


def raise_rank(act: Action, attribute: str, added: int) -> None:
  """Add experience to the pilot attribute's rank, raising the rank as the
  needs of rules/cards.toml say."""
  needs = rules.current().cards.master_rank_needed

  def need(rank: int) -> int:
    return next(n for start, n in reversed(needs) if start <= rank)

  row = act.find("userCardAttributeRankList", attribute) or {
    "attribute": attribute,
    "createdAt": now(),
    "exp": 0,
    "level": 1,
  }
  level, experience = row["level"], row["exp"] + added
  while experience >= need(level):
    experience -= need(level)
    level += 1
  act.put(
    "userCardAttributeRankList",
    {
      **row,
      "level": level,
      "exp": experience,
      "nextCardAttributeRank": {"id": level + 1, "exp": need(level)},
    },
  )


@action("card/enforce/revision")
def enforce_revision(act: Action, body: Body) -> None:
  """The next revision (awakening) of a pilot {userCardId}."""
  _, row, card = pilot(act, body)
  step = json_obj(card, "revisionGroup").get(f"revision{row['revision'] + 1}")
  if step is None or row["revision"] >= card["rarity"]["maxRevision"]:
    raise ActionError("エラー", "これ以上覚醒できません。")
  pay(
    act,
    {GOLD: step["needGold"], **item_costs(step, "needItemId", "needQuantity")},
  )
  raise_rank(act, card["attribute"], master_exp(step))
  revision = row["revision"] + 1
  grown = training.restat(
    {**row, "revision": revision, "revisionClass": revision // 3 + 1}, card
  )
  finish(act, grown, False)
  challenges.update(act, {"CARD_REVISION_TIMES_COUNT": 1})


# Limit break conversion ----------------------------------------------------


@action("card/disassemble/limitBreak")
def disassemble_limit_break(act: Action, body: Body) -> None:
  """Convert pilots' own limit break items {disassembleList: [{cardId, num}]}
  into medals, `disassembleNum` of the pilot's rarity for each (verified for
  two-star pilots; the row stays at 0)."""
  entries = [as_json(e) for e in json_list(as_json(body), "disassembleList")]
  wanted = [(e.get("cardId"), e.get("num")) for e in entries]
  choice = "変換するアイテムを選択してください。"
  if not wanted or len({card_id for card_id, _ in wanted}) < len(wanted):
    raise ActionError("エラー", choice)
  medals = 0
  for card_id, num in wanted:
    if not (isinstance(card_id, int) and isinstance(num, int) and num > 0):
      raise ActionError("エラー", choice)
    card = training.data().cards.get(card_id)
    own = act.find("userCardLimitBreakList", card_id)
    if card is None or own is None:
      raise ActionError("エラー", choice)
    if own["quantity"] < num:
      raise ActionError("エラー", "変換するアイテムが足りません。")
    act.put(
      "userCardLimitBreakList", {**own, "quantity": own["quantity"] - num}
    )
    medals += num * card["rarity"]["disassembleNum"]
  training.change_item(act, rules.current().cards.disassemble_item, medals)


# Costumes ------------------------------------------------------------------


def owns_costume(act: Action, costume: Json) -> bool:
  """A CHARA costume is owned with its userCostumeList row, a CARD costume
  with the pilot whose default costume it is."""
  if act.find("userCostumeList", costume["costumeId"]):
    return True
  return costume["type"] == "CARD" and any(
    training.data().cards.get(row["cardId"], {}).get("defaultCostumeId")
    == costume["costumeId"]
    for row in act.list("userCardList")
  )


@action("card/costume/dressUp")
def dress_up(act: Action, body: Body) -> None:
  """Put a costume of the pilot's character on a pilot {userCardId,
  costumeId} (verified: the answer is the changed pilot row)."""
  request, row, card = pilot(act, body)
  costume_id = request.get("costumeId")
  costume = COSTUMES.get(costume_id) if isinstance(costume_id, int) else None
  if costume is None or costume["charaId"] != card["charaId"]:
    raise ActionError("エラー", "このコスチュームは着用できません。")
  if not owns_costume(act, costume):
    raise ActionError("エラー", "このコスチュームは所持していません。")
  finish(act, {**row, "costumeId": costume["costumeId"]}, False)


def set_bookmark(act: Action, body: Body, marked: bool) -> None:
  chara_id = as_json(body).get("charaId")
  row = (
    act.find("userCharaList", chara_id) if isinstance(chara_id, int) else None
  )
  if row is None:
    raise ActionError("エラー", "キャラクターが見つかりません。")
  act.put("userCharaList", {**row, "bookmarkCostume": marked})


@action("chara/addBookmarkCostume")
def add_bookmark(act: Action, body: Body) -> None:
  """Bookmark the costume of a character {charaId} (verified)."""
  set_bookmark(act, body, True)


@action("chara/removeBookmarkCostume")
def remove_bookmark(act: Action, body: Body) -> None:
  set_bookmark(act, body, False)


# Flags ---------------------------------------------------------------------


def set_flag(act: Action, body: Body, field: str, value: bool) -> None:
  _, row, _ = pilot(act, body)
  finish(act, {**row, field: value}, False)


@action("card/addFavorite")
def add_favorite(act: Action, body: Body) -> None:
  set_flag(act, body, "favorite", True)


@action("card/removeFavorite")
def remove_favorite(act: Action, body: Body) -> None:
  set_flag(act, body, "favorite", False)


@action("card/archive/view")
def view_archive(act: Action, body: Body) -> None:
  """The pilot's archive was looked at: it is no longer new."""
  set_flag(act, body, "isArchiveNew", False)
