"""The present box (プレゼントボックス, docs/44-presents.md): rewards wait here
until the player receives them.

Read from the client (js/view/user/PresentBoxPopupView.js,
template/user/PresentBoxPopup.html, js/system/apiPathMapping.js); no real
answer was captured. The client asks for the list with POST page/PresentList
{page} and the history with POST page/PresentHistory {page}; it receives
with POST present/receive {presentIds} or present/receive/all {total}. A
present: id, presentType (ITEM, CARD, KMF), itemId, cardId or genericId,
quantity, displayName, presentComment, createdAt, expiredAt. Pilots and
KMFs already owned are flagged in the list (convertedToUserCardLimitBreak
and userCardLimitBreakNum, convertedToUserKnightmareFrameKey and
userKnightmareFrameKeyNum); the result popup shows those flags.

The account keeps its presents in the rows presentList and
presentHistoryList (actions.HIDDEN_MODELS: stored, never answered as
models). Receiving gives items directly and pilots and KMFs as a gacha pull
does. MyPage's presentCount is the number of presents waiting.
"""

from offline_server import gacha
from offline_server.actions import ActionError, action
from offline_server.store import new_row_id, now

HISTORY_KEEP = 100
LIMIT_BREAK = gacha.DUPLICATE_LIMIT_BREAK


def display_name(kind, target):
  if kind == "ITEM":
    return gacha.DATA["items"].get(target, {}).get("name", target)
  if kind == "CARD":
    card = gacha.DATA["cards"].get(target, {})
    chara = gacha.DATA["charas"].get(card.get("charaId"), {})
    return f"[{card.get('name', '')}]{chara.get('fullName', '')}"
  return gacha.DATA["kmfs"].get(target, {}).get("name", str(target))


def add(act, code, times=1, comment=""):
  """Put a reward code (ITEM_<itemId>_<n>, CARD_<cardId>_<n>,
  KMF_<kmfId>_<n>) into the account's present box, times over."""
  kind, _, rest = code.partition("_")
  target, _, num = rest.rpartition("_")
  if kind != "ITEM":
    target = int(target)
  row = {
    "id": new_row_id(),
    "presentType": kind,
    "quantity": int(num) * times,
    "displayName": display_name(kind, target),
    "presentComment": comment,
    "createdAt": now(),
    "expiredAt": None,
  }
  row[{"ITEM": "itemId", "CARD": "cardId"}.get(kind, "genericId")] = target
  act.put("presentList", row)


def waiting(act):
  """The presents in the box, newest first, with the duplicate flags."""
  cards = {c["cardId"] for c in act.list("userCardList")}
  kmfs = {k["knightmareFrameId"] for k in act.list("userKnightmareFrameList")}
  out = []
  for row in sorted(
    act.list("presentList"), key=lambda r: r["createdAt"], reverse=True
  ):
    row = dict(row)
    if row["presentType"] == "CARD" and row["cardId"] in cards:
      row.update(
        convertedToUserCardLimitBreak=True,
        userCardLimitBreakNum=LIMIT_BREAK * row["quantity"],
      )
    if row["presentType"] == "KMF" and row["genericId"] in kmfs:
      row.update(
        convertedToUserKnightmareFrameKey=True,
        userKnightmareFrameKeyNum=row["quantity"],
      )
    out.append(row)
  return out


def count(rows):
  """MyPage's presentCount; rows(model) loads the account's rows."""
  return len(rows("presentList"))


def page_fields(name, rows):
  return {"presentCount": count(rows)} if name == "MyPage" else {}


@action("page/PresentList")
def present_list(act, body):
  presents = waiting(act)
  act.extra.update(
    presentList=presents,
    presentCount=len(presents),
    presentCountPerPage=len(presents),
  )


@action("page/PresentHistory")
def present_history(act, body):
  history = sorted(
    act.list("presentHistoryList"), key=lambda r: r["receivedAt"], reverse=True
  )
  act.extra.update(
    presentList=history,
    presentCount=len(history),
    presentCountPerPage=len(history),
  )


def receive(act, ids):
  if gacha.DATA is None:
    raise ActionError("エラー", "プレゼントは準備中です。")
  by_id = {r["id"]: r for r in act.list("presentList")}
  received = []
  for present_id in ids:
    row = by_id.get(present_id)
    if row is None:
      continue
    created = now()
    kind, qty = row["presentType"], row["quantity"]
    if kind == "ITEM":
      gacha.give_reward(act, f"ITEM_{row['itemId']}_{qty}", 1, created)
    elif kind == "CARD":
      for _ in range(qty):
        gacha.give(act, row["cardId"], created)
    elif kind == "KMF":
      for _ in range(qty):
        gacha.add_kmf(act, row["genericId"], created)
    act.delete("presentList", present_id)
    act.put("presentHistoryList", {**row, "receivedAt": created})
    received.append(present_id)
  history = sorted(
    act.list("presentHistoryList"), key=lambda r: r["receivedAt"]
  )
  for old in history[: max(0, len(history) - HISTORY_KEEP)]:
    act.delete("presentHistoryList", old["id"])
  act.extra["receivedIds"] = received
  return received


@action("present/receive")
def receive_some(act, body):
  ids = (body or {}).get("presentIds") if isinstance(body, dict) else None
  if not receive(act, ids or []):
    act.extra["expired"] = True


@action("present/receive/all")
def receive_all(act, body):
  receive(act, [r["id"] for r in act.list("presentList")])
  act.extra["failed"] = False
