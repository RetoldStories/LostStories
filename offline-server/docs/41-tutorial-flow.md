# Tutorial flow (what the server must do)

Updated 2026-11-13. Audience: you and Claude. Related: [Our server: design](40-our-server.md), [Account models](32-account-models.md), [Actions and state updates](33-actions.md).

Read from the web app code (`js/tutorial/*`, `js/user/TopPage.js`, `js/quest/QuestBackground.js`, `js/common/backboneCommon.js`). Nothing was seen on the wire. **Verified** = read in the code, **inferred** = what the server must do because the client does not, **unknown** = the code does not show it.

## In short

1. **The client never sets the next tutorial step.** It only reads `user.tutorialId` from whatever the server sends back (verified: `backboneCommon.js` calls `tutorialUtil.setId(user.tutorialId)` on every merged response, and switches the tutorial helper off when `user` has no `tutorialId`). So the **server owns the state machine**. This is exactly what an own server has to implement, and it can be small.
2. **The tutorial is about 9 calls and 5 pages.** The calls are `user/create`, `prologue/set/name`, `tutorial/start`, `gacha/draw`, `tutorial/deck/save`, `gameUser/initialize`, `tutorial/battle/start`, the normal `battle/end`, and `gameUser/set/sex` plus `gameUser/set/name`.
3. **The account is only created late.** `gameUser` (the player's game profile) does not exist before `TU0400`. It is created by `POST gameUser/initialize`. Before that only `user` exists.
4. **Finished means `tutorialId` null or absent.** Then the client goes to `MyPage` (verified, see [Account models](32-account-models.md)).

## States and where the client resumes

Verified in `TutorialUtil.js` (`resumeUrl`). If the app starts while `tutorialId` is set and is not `OP0010`, `TopPage` jumps to this page.

| `tutorialId` | Resume page | What happens there |
|---|---|---|
| `OP0000` / `OP0010` | none (prologue) | Prologue in Unity, name and sex entry in Unity. `OP` states are handled by `TutorialMyPage` and `TopPage` themselves |
| `TU0100` | `TutorialMyPage` | One story scene `Tutorial_TU0100_2`, one overlay step, then to the gacha |
| `TU0201` | `TutorialGachaTop` | Five overlay steps, the player is made to press the draw button |
| `TU0202` | `TutorialGachaResult` | Result animation, five overlay steps |
| `TU0301` | `TutorialDeckTop` | 49 overlay steps, the player is guided to set five pilots and five KMF |
| `TU0400` | `TutorialMyPage` | No overlay. Creates the `gameUser` (see below) |
| `TU0401` | `TutorialMyPage` | 12 overlay steps, ends in the first battle |
| `TU0405` | `QuestBackground` | Battle start screen |
| `TU0500` | `TutorialMyPage` | Story scene `Tutorial_TU0500_1`, then name and sex are saved, tutorial ends |

## Call sequence

The "state after" column is **inferred**: the code does not show which call changes `tutorialId`, only what the screens show for each value.

| # | Client does | Call | Needed in the response | State after (inferred) |
|---|---|---|---|---|
| 1 | Title page, no `user.id`: start popup, prologue, then | `POST user/create` (empty body) | `user` with `id`, `snsUserId`, `tutorialId` | `OP0000` |
| 2 | `TutorialMyPage` starts with an `OP` id. Unity delivers `name` and `sex` | `POST prologue/set/name` `{name, sex}` | state models (`user`) | `OP0010` |
| 3 | right after | `POST tutorial/start` `{}` | `user`, probably the first master models | `TU0100` |
| 4 | Story scene, overlay step 1 `finish`, then page change `#/TutorialGachaTop` (no call) | `GET page/TutorialGachaTop` | `user`, `cardList`, `knightmareFrameList`, `knightmareFrameCustomizeList`, plus `gachaScheduleList` and `userGachaGroupList` from the page JSON | `TU0201` (set when the page is served, see below) |
| 5 | Step 4 `selectDecide` presses the draw button | `POST gacha/draw` `{gachaScheduleId, gachaBeanKind}` | draw result with `gachaAnimation`, new card rows | `TU0202` |
| 6 | Client goes to `#/TutorialGachaResult` | `GET page/TutorialGachaResult` | same models | `TU0202` |
| 7 | Step 5 `finish`, page change `#/TutorialDeckTop` | `GET page/TutorialDeckTop` | `user`, `gameUser`, `cardList`, `charaList`, `knightmareFrameList`, `knightmareFrameCustomizeList` | `TU0301` |
| 8 | 49 steps. Last step `finish` posts the deck | `POST tutorial/deck/save` `{cardIdList[5], knightmareFrameCustomizeIdList[5]}` | state models, `user` | `TU0400` |
| 9 | Client goes to `#/TutorialMyPage` | `GET page/TutorialMyPage`, then `POST gameUser/initialize` (null body) when no `gameUser` is stored | `gameUser` with `playerId`, plus `user`, `userStatusList`, cards, KMF | `TU0401` |
| 10 | 12 overlay steps: to `QuestTop`, to `MainStoryTop`, battle tab (map `101101`), select the quest of type `TUTORIAL` (id `1000` as fallback), confirm | `POST tutorial/battle/start` `{questId: 1000}` | `battle` key with the battle description (same shape as `battle/start`, see [Actions and state updates](33-actions.md)) | `TU0405` |
| 11 | Unity plays the battle, the web app posts the result | `POST battle/end` | quest result rows | `TU0500` |
| 12 | `QuestResult` page, `AFTERBATTLE` overlay, tap, back to `#/TutorialMyPage` | none | | `TU0500` |
| 13 | Story scene `Tutorial_TU0500_1`. If `gameUser` has no `sex` and `name`: | `POST gameUser/set/sex` `{sex}`, then `POST gameUser/set/name` `{name}` | `gameUser` | **null / absent** |
| 14 | The client sets `isTutorial` to false and goes to `#/MyPage` | | | done |

Notes:
- **Step 4 and 7 (inferred):** the client moves between these pages without any action call, yet it resumes at the matching page for `TU0201` and `TU0301`. So either the page response itself carries the new `tutorialId`, or the server derives it. The simplest consistent rule for our server is: **serving a tutorial page sets the matching state** (`TutorialGachaTop` sets `TU0201`, `TutorialDeckTop` sets `TU0301`).
- **Step 9 (verified reading, inferred meaning):** with `TU0400` the page skips the overlay and only runs "if no `gameUser` stored: clear `localStorage`, `POST gameUser/initialize`, then ask Unity for player info". The overlay that follows is the one for the id returned by that call, so `gameUser/initialize` has to return `TU0401`.
- **Step 13 (verified):** the `sex` and `name` come from Unity's prologue input (`tutorialPlayer`), not from the web app.
- **Tutorial gacha:** the serif says a star-4 card is guaranteed ("★4が、必ずひとりはでるよー"). The popup shows a 10-draw when `beanKind` contains `10`. Which cards come out is decided by the server (unknown).
- **Models are named differently on tutorial pages:** they request `cardList`, `knightmareFrameList`, `knightmareFrameCustomizeList` and `charaList` (master lists) and not the per-account `userCardList` and so on. The per-account rows come back in the action responses.

## Seen with the real client (2026-11-13)

First run of the unmodified game against our server, in the test VM ([Testing in a Hyper-V VM](../../docs/server/42-testing-in-a-vm.md)). Only login was built; every other call got `200 {}`. Request paths from the server log, in order:

| # | Request | Our answer | Note |
|---|---|---|---|
| 1 | `GET catalog.hash`, `HEAD Json_catalog.json`, `GET Json_catalog.hash`, `HEAD Binary_catalog.json`, `GET Binary_catalog.hash` | Files | Boot, as in [Boot sequence](31-boot-sequence.md) |
| 2 | Title page images, `GET page/TopPage`, `POST user/create` | Login | Works |
| 3 | **`POST user/terms/read`** | `200 {}` | Terms accepted on the title page. **Belongs to the first start too**, was missing from the call sequence above |
| 4 | Catalogs again, `GET filelist.json` (twice) | Files | |
| 5 | Prologue in Unity, about 6 minutes, no server calls | | Name and gender entry included |
| 6 | `GET page/TutorialMyPage` | `user` with `OP0000` | |
| 7 | `POST prologue/set/name`, `POST tutorial/start` | `200 {}` | **No `user` with a new `tutorialId`** |
| 8 | `POST system/logger` | `200 {}` | The client reports an error. Our server discards the body |
| 9 | `GET page/TopPage`, then a full reload of the web app (`index.html`), `GET page/TopPage` again, title page | | **Loop:** the client gives up and restarts at the title |

Confirms steps 1 to 3 of the call sequence above and that the client depends on the `user` in the action responses. Not seen yet: everything from `TU0100` on.

## Deck payload (verified)

`tutorialDeckSaveArray()` builds `{cardIdList: [5 ids], knightmareFrameCustomizeIdList: [5 ids]}` from `deckArr[0].cardId1..5` and `knightmareFrameId1..5`. The slots are `pos1 KNIGHT`, `pos2 QUEEN`, `pos3 ROOK`, `pos4 BISHOP`, `pos5 KING` for the pilots. The KMF for each slot is a `NEAR` type for slots 1 and 3 and a `FAR` type for slots 2, 4 and 5. The server must store these as the player's first deck (`userDeckList`).

## What the server has to provide

- One `TUTORIAL` quest in `userQuestList` with `questId 1000` (verified: the client searches `userQuestList` for `quest.questType == "TUTORIAL"`), and the main story map `101101` visible.
- The cards from the tutorial gacha in `cardList` and the player's own KMF, so the deck screen has something to select (unknown which ones the real server gives).
- `tutorial/battle/start` must answer in the shape of a normal `battle/start` (see [Actions and state updates](33-actions.md)). Unity decides the battle itself. In `BattleUIController.cs` the tutorial navigation assets are used for every quest type except `PROLOGUE` (verified in the C#, not followed further).

## Real responses

**Not available locally.** The web cache holds only `GET` page responses, none of them a tutorial page. The master lists, logs and C# code hold no tutorial data either. The real responses exist only on the wire: a capture of a fresh account's tutorial (needs a new DMM account and your OK), or build from the code and correct in a live test.

## Unknown, needs a live test or a capture

- Response bodies of every tutorial call above. Only their consumers are known.
- The real start grant (cards, items, statuses, chapter flags) after the tutorial.
- Whether the real server advances the state on a page request or in an earlier call (steps 4 and 7).
- Whether `battle/end` or a separate call moves `TU0405` to `TU0500`.
- Which `userStatusList` rows exist at that point (action points `ACP` are needed because `MyPage` schedules a notification from them, see [Actions and state updates](33-actions.md)).
