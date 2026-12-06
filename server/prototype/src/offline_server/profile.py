"""Profile settings (server/docs/52-profile.md): the player's name, comment,
sex, birthday, emblem, BGM, background, home KMFs, the pilots shown on the
profile and on the main menu, and the announcement and review flags.

Read from the web app code (js/profile/MyProfile.js, js/user/
ChangeBackground.js, EmblemTop.js, BgmSetting.js, AnnounceView.js,
gacha/GachaResult.js); no real answer was captured. Every action answers the
changed gameUser object. gameUser/review/reject and gameUser/initialize are
not built (the page says why).
"""

import calendar

from offline_server import cards, training
from offline_server.actions import Action, ActionError, action
from offline_server.store import now
from offline_server.wire import Body, Json, as_json


@action("gameUser/set/favorite")
def set_favorite(act: Action, body: Body) -> None:
  """The favorite pilot of the profile."""
  _, row, _ = cards.pilot(act, body)
  act.update("gameUser", favoriteUserCardId=row["userCardId"])


@action("gameUser/set/mypage")
def set_my_page(act: Action, body: Body) -> None:
  """The pilot on the main menu: `myPageCardId` is the pilot's card id and
  `myPageCard` its master card, as the account is made with them."""
  _, _, card = cards.pilot(act, body)
  act.update("gameUser", myPageCardId=card["cardId"], myPageCard=card)
  act.count("CHANGE_HOME_CHARACTER", 1)


# The game's limits (the popups of js/profile/MyProfile.js).
NAME_LENGTH = 8
COMMENT_LENGTH = 60
SEXES = ("MALE", "FEMALE")
BGM_KEYS = (
  "home",
  "quest",
  "battle",
  "gacha",
  "arena",
  "guild",
  "deck",
  "training",
  "boss",
)
HOME_KMF_SLOTS = range(1, 7)
ERROR = "エラー"


def refuse(text: str) -> ActionError:
  """The popup for a request the client would not send. The text is made up."""
  return ActionError(ERROR, text)


def text_field(body: Body, name: str, longest: int, empty_ok: bool) -> str:
  """A text of the request, within the game's length."""
  value = as_json(body).get(name)
  if (
    not isinstance(value, str)
    or len(value) > longest
    or not (value or empty_ok)
  ):
    raise refuse("入力内容が正しくありません。")
  return value


@action("gameUser/set/name")
def set_name(act: Action, body: Body) -> None:
  """The player's name: 1 to 8 characters."""
  act.update("gameUser", name=text_field(body, "name", NAME_LENGTH, False))


@action("gameUser/set/comment")
def set_comment(act: Action, body: Body) -> None:
  """The self-introduction: up to 60 characters, may be empty."""
  act.update(
    "gameUser", comment=text_field(body, "comment", COMMENT_LENGTH, True)
  )


@action("gameUser/set/sex")
def set_sex(act: Action, body: Body) -> None:
  sex = as_json(body).get("sex")
  if sex not in SEXES:
    raise refuse("性別が正しくありません。")
  act.update("gameUser", sex=sex)


@action("gameUser/set/birthDay")
def set_birthday(act: Action, body: Body) -> None:
  """The birthday, month and day as the popup sends them (text numbers).
  29 February is allowed, as the popup's day list allows it."""
  request = as_json(body)
  try:
    month, day = int(request["birthMonth"]), int(request["birthDay"])
  except (KeyError, TypeError, ValueError):
    raise refuse("誕生日が正しくありません。") from None
  if not (1 <= month <= 12 and 1 <= day <= calendar.monthrange(2024, month)[1]):
    raise refuse("誕生日が正しくありません。")
  act.update("gameUser", birthMonth=month, birthDay=day)


@action("gameUser/set/emblem")
def set_emblem(act: Action, body: Body) -> None:
  """An emblem the account has."""
  emblem_id = as_json(body).get("emblemId")
  if not isinstance(emblem_id, int) or not act.find(
    "userEmblemList", emblem_id
  ):
    raise refuse("エンブレムが見つかりません。")
  act.update("gameUser", emblemId=emblem_id)


def bgm_item(body: Json, key: str) -> str:
  """A BGM item of the master list named by the request's key."""
  item_id = body.get(key)
  item = (
    training.data().items.get(item_id) if isinstance(item_id, str) else None
  )
  if item is None or item.get("itemType") != "BGM":
    raise refuse("BGMが見つかりません。")
  return str(item_id)


@action("gameUser/set/bgm")
def set_bgm(act: Action, body: Body) -> None:
  """The BGM of one place: the request has one `<place>BgmItemId`."""
  request = as_json(body)
  keys = [
    f"{place}BgmItemId" for place in BGM_KEYS if f"{place}BgmItemId" in request
  ]
  if len(keys) != 1:
    raise refuse("BGMが正しくありません。")
  act.update("gameUser", **{keys[0]: bgm_item(request, keys[0])})


@action("gameUser/unset/bgm")
def unset_bgm(act: Action, body: Body) -> None:
  """Back to the default BGM of one place: `unset<Place>Bgm: true`."""
  request = as_json(body)
  places = [
    place for place in BGM_KEYS if request.get(f"unset{place.capitalize()}Bgm")
  ]
  if len(places) != 1:
    raise refuse("BGMが正しくありません。")
  act.update("gameUser", **{f"{places[0]}BgmItemId": None})


@action("gameUser/set/display")
def set_display(act: Action, body: Body) -> None:
  """The main menu's background: a group the account has."""
  group_id = as_json(body).get("backgroundGroupId")
  if not isinstance(group_id, int) or not act.find(
    "userBackgroundGroupList", group_id
  ):
    raise refuse("背景が見つかりません。")
  act.update("gameUser", backgroundGroupId=group_id)


@action("gameUser/save/homeKnightmareFrameCustomize")
def save_home_kmf(act: Action, body: Body) -> None:
  """The KMFs shown at home, six slots. A slot the request leaves out is
  emptied; each part must be the account's. gameUser keeps the row id and the
  master id of each."""
  request = as_json(body)
  fields: Json = {}
  for slot in HOME_KMF_SLOTS:
    user_part_id = request.get(f"homeUserKnightmareFrameCustomizeId{slot}")
    part = (
      act.find("userKnightmareFrameCustomizeList", user_part_id)
      if isinstance(user_part_id, str) and user_part_id
      else None
    )
    if user_part_id and part is None:
      raise refuse("KMFが見つかりません。")
    fields[f"homeUserKnightmareFrameCustomizeId{slot}"] = (
      user_part_id if part else ""
    )
    fields[f"homeKnightmareFrameCustomizeId{slot}"] = (
      part["knightmareFrameCustomizeId"] if part else 0
    )
  act.update("gameUser", **fields)


@action("gameUser/read/announcement")
def read_announcement(act: Action, body: Body) -> None:
  """The announcements are read now (the client counts the newer ones)."""
  act.update("gameUser", announcementViewAt=now())


@action("gameUser/review/accept")
def accept_review(act: Action, body: Body) -> None:
  """The gacha result page asks for a store review once; afterwards the
  status is ACCEPTED (the only value ever recorded)."""
  act.update("gameUser", userReviewStatus="ACCEPTED")
