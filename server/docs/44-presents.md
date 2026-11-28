# Present box

The present box (プレゼントボックス) holds rewards until the player receives them: exchange rewards, and (in the real game) mission and event rewards, compensation, and KMFs over the holding limit. **Everything here is read from the client** (`js/view/user/PresentBoxPopupView.js`, `template/user/PresentBoxPopup.html`, `js/system/apiPathMapping.js`); no real answer was ever captured. **Verified** = read in the code, **inferred** = what the server must do, **unknown** = not seen.

## Calls (verified)

| Call | Body | Answer the client reads |
|---|---|---|
| `POST page/PresentList` | `{page}` | `presentList` (the presents), `presentCount` (0 shows "no presents"), `presentCountPerPage` (shown as the count) |
| `POST page/PresentHistory` | `{page}` | The same fields, for received presents |
| `POST present/receive` | `{presentIds: [id]}` | `receivedIds`; `expired` or `failed` show an error popup; `gachaAnimation` plays a pull animation; the account rows are merged |
| `POST present/receive/all` | `{total}` (the `presentCount` of the page) | `receivedIds`, `failed` (some could not be received), `gachaAnimation` |

`MyPage` carries `presentCount` too: the menu's badge and a voice line when presents wait.

## A present (verified)

| Field | Meaning |
|---|---|
| `id` | Its id, sent back to receive it |
| `presentType` | `ITEM`, `CARD` or `KMF` |
| `itemId`, `cardId`, `genericId` | What it is: an item id; a card id; for a KMF its `knightmareFrameId` in `genericId`. An item id `COSTUME_<id>` is a costume (receiving it adds the `userCostumeList` row, no item row; the shop sends them here, [Shop](48-shop.md)) |
| `quantity` | How many |
| `displayName` | The name shown (`[HERO_NAME]` is replaced by the player's name) |
| `presentComment` | Why it was sent |
| `createdAt`, `expiredAt` | Dates; `expiredAt` empty shows なし (no expiry) |
| `convertedToUserCardLimitBreak`, `userCardLimitBreakNum` | Set when the pilot is already owned: it becomes rockets, this many |
| `convertedToUserKnightmareFrameKey`, `userKnightmareFrameKeyNum` | Set when the KMF is already owned: it becomes core luminous, this many |

The client works out rarity, attribute, bonus KMF and images itself from its master lists. The result popup lists the received presents from its own copy of the list, so **the conversion flags must already be in the list** (inferred from the code).

## Our server

Built 2026-11-15 (`src/offline_server/presents.py`, tests in `tests/test_gacha.py`), tested in the VM the same day ([below](#vm-test-2026-11-15)).

- **Storage:** per account in the rows `presentList` and `presentHistoryList`, keyed by `id`. These are not client models, so they are never answered as such (`HIDDEN_MODELS` in `actions.py`); the client sees presents only through the two pages.
- **Filling:** `presents.add(act, rewardCode, times, comment)` takes a reward code (`ITEM_<id>_<n>`, `CARD_<id>_<n>`, `KMF_<id>_<n>`). Used by the gacha exchange (your decision, 2026-11-15: exchanged rewards land in the box), comment 「スカウト交換所での交換報酬です。」 (made up). No expiry.
- **The list:** newest first, all on one page, the conversion flags worked out when it is listed (a pilot: 15 rockets per copy; a KMF: 1 core luminous per copy).
- **Receiving:** items added; pilots and KMFs as in a gacha pull (new rows, or rockets and core luminous). Received presents move to the history (the last 100 are kept, with `receivedAt`). A present already gone answers `expired`.
- **MyPage `presentCount`:** the number of presents waiting.
- **Not built:** pages (everything on page 1), expiry, the KMF holding limit, presents that play a pull animation, other senders (missions, events; the login bonus is paid straight to the account, not through the box, your decision 2026-11-28).

### VM test 2026-11-15

Works: after 18 pulls on banner 9001 the exchange took Kallen 103048 for 200 points, the present box listed her, "receive all" gave her (already owned from a pull, so as 15 rockets, now 30), and the list was empty afterwards; the history holds her. Not yet tried: receiving a single present, a pilot not owned yet, the badge count on the menu.
