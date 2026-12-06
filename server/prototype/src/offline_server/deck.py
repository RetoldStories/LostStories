"""Deck formation (docs/45-decks.md): saving decks and their names.

Read from the client (js/deck/DeckFormation.js) and the captures: the
client posts deck/save {deckType, userCardIdList, userKnightmareFrameIdList}
(the pilots and their KMFs, in slot order), deck/saveList {userDeckInfoList:
[that, ...]} when several decks changed, and deck/set/name {deckType, name}
(1 to 10 characters). It merges the answer's userDeckList rows. A row is
{deckType, createdAt, name?, userCardId1..10, userKnightmareFrameId1..10};
the real server leaves empty slots out (verified, 17 decks in the captures:
MAIN1 to MAIN15, ARENA, MULTI_FRONT). The slots per deck are the status
MAX_DECK (10).
"""

import re

from offline_server.actions import Action, ActionError, action
from offline_server.store import now
from offline_server.wire import Body, Json, as_json, json_list

DECK_TYPES = re.compile(
  r"^(MAIN([1-9]|1[0-5])|ARENA|MULTI_FRONT|EXPEDITION[2-5]?)$"
)
NAME_MAX = 10
SLOTS = 10


def max_slots(act: Action) -> int:
  status = act.find("userStatusList", "MAX_DECK")
  return (status or {}).get("point") or SLOTS


def deck_row(act: Action, deck_type: object) -> Json:
  if not isinstance(deck_type, str) or not DECK_TYPES.match(deck_type):
    raise ActionError("エラー", "この部隊は編成できません。")
  return act.find("userDeckList", deck_type) or {
    "deckType": deck_type,
    "createdAt": now(),
  }


def save_one(act: Action, info: object) -> None:
  info = as_json(info)
  row = deck_row(act, info.get("deckType"))
  cards: list[str] = info.get("userCardIdList") or []
  kmfs: list[str] = info.get("userKnightmareFrameIdList") or []
  if len(cards) != len(kmfs) or len(cards) > max_slots(act):
    raise ActionError("エラー", "部隊の編成が正しくありません。")
  if len(set(cards)) != len(cards) or len(set(kmfs)) != len(kmfs):
    raise ActionError("エラー", "同じユニットを重ねて編成できません。")
  owned_cards = {c["userCardId"] for c in act.list("userCardList")}
  owned_kmfs = {
    k["userKnightmareFrameId"] for k in act.list("userKnightmareFrameList")
  }
  if not set(cards) <= owned_cards or not set(kmfs) <= owned_kmfs:
    raise ActionError("エラー", "所持していないユニットは編成できません。")
  row: Json = {
    k: v
    for k, v in row.items()
    if not k.startswith(("userCardId", "userKnightmareFrameId"))
  }
  for i, (card, kmf) in enumerate(zip(cards, kmfs, strict=True), 1):
    row[f"userCardId{i}"] = card
    row[f"userKnightmareFrameId{i}"] = kmf
  act.put("userDeckList", row)


@action("deck/save")
def save(act: Action, body: Body) -> None:
  save_one(act, body)


@action("deck/saveList")
def save_list(act: Action, body: Body) -> None:
  infos = json_list(as_json(body), "userDeckInfoList")
  if not infos:
    raise ActionError("エラー", "部隊の編成が正しくありません。")
  for info in infos:
    save_one(act, info)


@action("deck/set/name")
def set_name(act: Action, body: Body) -> None:
  body = as_json(body)
  name = body.get("name")
  if not isinstance(name, str) or not 1 <= len(name) <= NAME_MAX:
    raise ActionError("エラー", "部隊名は1～10文字で入力してください。")
  row = deck_row(act, body.get("deckType"))
  row["name"] = name
  act.put("userDeckList", row)
