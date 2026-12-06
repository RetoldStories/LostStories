"""Profile settings (server/docs/52-profile.md): the pilots shown on the
profile and on the main menu.

Read from the web app code (js/profile/MyProfile.js, js/user/
ChangeBackground.js); no real answer was captured. Both actions take the
account's pilot {userCardId} and answer the changed gameUser object.
"""

from offline_server import cards
from offline_server.actions import Action, action
from offline_server.wire import Body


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
