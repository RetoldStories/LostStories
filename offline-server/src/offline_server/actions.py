"""Actions: the game's POST calls that change account data.

An action answers like the real server (docs/33-actions.md, and the answers
in the 2026-11-14 capture): resultCode and currentTime, then only the rows it
changed, keyed by model name, plus fields of its own (for example `battle`).
The client merges collection rows by each model's unique key and replaces
object models as a whole; removed rows go in `deleted: {model: [keys]}`.

A handler is a function (Action, body) registered with @action("group/name")
for POST /api/group/name. body is the parsed JSON (the client posts
`application/JSON`), or the text of a text body. Unregistered POST calls are
not actions: the server answers them 200 {} and logs them.

The handler reads and changes the account through the Action:

  get(model), set(model, obj), update(model, **fields)
      object models (OBJECT_MODELS: user, gameUser, userArena); update takes
      wire names, e.g. update("user", tutorialId="TU0100")
  list(model), find(model, key), put(model, row), delete(model, key)
      collection models; rows carry the model's unique key (KEYS), delete
      takes the key with its wire type, which goes back as is in `deleted`
  extra[name] = value
      fields of the action's own, e.g. battle, battleResult, gachaAnimation,
      userQuestResultId

Reads see the action's own changes. run() holds the store lock for the whole
action and writes every change in one transaction at its end, so a handler
that fails leaves the account as it was.

Errors: raise ActionError(title, text). The server answers ERROR_STATUS (409)
with resultCode "error", title and errorTxt, which the client shows in a popup.
An unknown account is such an error. The server logs one line per action with
the changed model names, never values.
"""

from offline_server.store import now

# Unique key of each collection model, the field the client merges rows by
# (js/common/storageSearchKey.js, verified; docs/33-actions.md). Object
# models (OBJECT_MODELS) are replaced as a whole and need no key.
KEYS = {
  "userStatusList": "statusId",
  "userCharaList": "charaId",
  "userCardList": "userCardId",
  "userCardLimitBreakList": "cardId",
  "userCardAttributeRankList": "attribute",
  "userCostumeList": "costumeId",
  "userEmblemList": "emblemId",
  "userKnightmareFrameList": "userKnightmareFrameId",
  "userKnightmareFrameCustomizeList": "userKnightmareFrameCustomizeId",
  "userKnightmareFrameKeyList": "knightmareFrameId",
  "userKnightmareFrameDevelopmentList": "frameNo",
  "userKnightmareFrameCollectionList": "knightmareFrameId",
  "userItemList": "itemId",
  "userChapterList": "chapterId",
  "userStoryList": "storyId",
  "userQuestList": "questId",
  "userDailyQuestList": "dailyTypeName",
  "userChallengeQuestDetailList": "challengeQuestDetailId",
  "userExpeditionAreaList": "areaId",
  "userEventExpeditionAreaList": "eventId",
  "userEventMultiFrontMapList": "mapId",
  "userEventMultiFrontGimmickList": "gimmickId",
  "userEventMultiFrontUsedGimmickList": "gimmickId",
  "userEventMultiFrontTotalRewardList": "clearNum",
  "userEventHighStrategicCommandList": "areaId",
  "userEventHighStrategicCommandRewardList": "viewUniqueKey",
  "userTrainingList": "trainingRoomId",
  "userGachaKindList": "gachaKindId",
  "userGachaPointList": "gachaScheduleId",
  "userGachaGroupPointList": "gachaGroupId",
  "userGachaGroupList": "gachaGroupId",
  "userDeckList": "deckType",
  "userDailyChallengeList": "challengeId",
  "userWeeklyChallengeList": "challengeId",
  "userTotalChallengeList": "challengeId",
  "userBeginnerChallengeList": "challengeId",
  "userLimitedChallengeList": "challengeId",
  "userSideTotalChallengeList": "challengeId",
  "userEntangleTotalChallengeList": "challengeId",
  "userShopItemList": "shopItemId",
  "userSubscriptionList": "moneyCode",
  "userCommonMoneyBonusList": "moneyCode",
  "userBackgroundGroupList": "backgroundGroupId",
  # Our own, not client models (HIDDEN_MODELS): the present box.
  "presentList": "id",
  "presentHistoryList": "id",
}
# Rows the server stores per account but never answers as models: the
# client sees presents only through the present box pages (presents.py).
HIDDEN_MODELS = {"presentList", "presentHistoryList"}
# The client stores these as one object each (`model` in models.tsv).
OBJECT_MODELS = {"user", "gameUser", "userArena"}
# HTTP status of an error answer. The client shows `title` and `errorTxt` in
# a popup for any status but 200, 400, 404, 429 and 502; the real server's
# status is unknown.
ERROR_STATUS = 409

HANDLERS = {}


class ActionError(Exception):
  """An error the client shows in a popup (title, text)."""

  def __init__(self, title, text):
    super().__init__(f"{title}: {text}")
    self.title = title
    self.text = text

  def answer(self):
    return {
      "resultCode": "error",
      "currentTime": now(),
      "title": self.title,
      "errorTxt": self.text,
    }


def action(name):
  """Register a handler for POST /api/<name>."""

  def register(handler):
    HANDLERS[name] = handler
    return handler

  return register


class Action:
  """One account during one action: reads see this action's own changes."""

  def __init__(self, store, user):
    self.store = store
    self.sns_user_id = user["snsUserId"]
    self.objects = {"user": user}
    self.changed_objects = set()
    self.rows = {}
    self.deleted = {}
    self.extra = {}

  # Object models -----------------------------------------------------------

  def get(self, model):
    """The current object model (a copy), or None if the account has none."""
    if model not in OBJECT_MODELS:
      raise ValueError(f"{model} is not an object model")
    if model not in self.objects:
      self.objects[model] = self.store.load_object(self.sns_user_id, model)
    obj = self.objects[model]
    return dict(obj) if obj is not None else None

  def set(self, model, obj):
    """Replace an object model."""
    if model not in OBJECT_MODELS:
      raise ValueError(f"{model} is not an object model")
    self.objects[model] = dict(obj)
    self.changed_objects.add(model)

  def update(self, model, **fields):
    """Change fields of an object model (wire names); returns the result."""
    obj = self.get(model) or {}
    obj.update(fields)
    self.set(model, obj)
    return obj

  # Collection models -------------------------------------------------------

  def list(self, model):
    """The current rows of a collection model, with this action's changes."""
    key = KEYS[model]
    rows = {
      str(row[key]): row
      for row in self.store.load_rows(self.sns_user_id, model)
    }
    for k in self.deleted.get(model, {}):
      rows.pop(k, None)
    rows.update(self.rows.get(model, {}))
    return [dict(row) for row in rows.values()]

  def find(self, model, key):
    """One row by its unique key, or None."""
    field = KEYS[model]
    return next(
      (row for row in self.list(model) if str(row[field]) == str(key)), None
    )

  def put(self, model, row):
    """Add or replace a row (it must carry the model's unique key)."""
    key = str(row[KEYS[model]])
    self.rows.setdefault(model, {})[key] = dict(row)
    self.deleted.get(model, {}).pop(key, None)

  def delete(self, model, key):
    """Remove a row by its unique key (given with its wire type)."""
    if model not in KEYS:
      raise KeyError(model)
    self.rows.get(model, {}).pop(str(key), None)
    self.deleted.setdefault(model, {})[str(key)] = key

  # Answer ------------------------------------------------------------------

  def answer(self):
    """Only what changed, in the client's wire form, plus extra fields."""
    out = {}
    for model in sorted(self.changed_objects):
      out[model] = self.objects[model]
    for model, by_key in self.rows.items():
      if by_key and model not in HIDDEN_MODELS:
        out[model] = list(by_key.values())
    deleted = {
      model: list(keys.values())
      for model, keys in self.deleted.items()
      if keys and model not in HIDDEN_MODELS
    }
    if deleted:
      out["deleted"] = deleted
    out.update(self.extra)
    return out

  def save(self):
    self.store.save_changes(
      self.sns_user_id,
      {m: self.objects[m] for m in self.changed_objects},
      self.rows,
      {model: list(keys) for model, keys in self.deleted.items()},
    )


def known(name):
  return name in HANDLERS


def apply(store, user, change):
  """Run change(Action) for an account outside a request's action, e.g.
  to make rows a page reads; the changes are saved, nothing is answered."""
  with store.lock:
    act = Action(store, user)
    change(act)
    act.save()


def run(store, name, sns_user_id, body):
  """Run a registered action for an account; returns the answer fields.

  Raises ActionError for an unknown account or a refusal by the handler.
  """
  with store.lock:
    user = store.find_user(sns_user_id)
    if user is None:
      raise ActionError("エラー", "アカウントが見つかりません。")
    act = Action(store, user)
    HANDLERS[name](act, body)
    act.save()
  return act.answer()
