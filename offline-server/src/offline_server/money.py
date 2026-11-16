"""Paid currency: the shop's products (money/init).

The menu posts money/init {} and hands the answer's commonMoneyInitInfo to
Unity (INITIALIZE_PURCHASE). The real server answers the shop's products,
[{productId, subscription}] (78 in the capture of 2026-11-15), but the PC
client ignores them: its InitializePurchase always reports
NoProductsAvailable (Zero.Web.Command.Purchase/InitializePurchase.cs,
verified). Nothing can be bought offline, so the list stays empty.
"""

from offline_server.actions import Action, action
from offline_server.wire import Body


@action("money/init")
def money_init(act: Action, body: Body) -> None:
  act.extra["commonMoneyInitInfo"] = []
