# Profile settings

The player's profile has 14 `gameUser` actions (name, comment, sex, birthday, emblem, BGM, the pilots shown, the home KMF, the announcement flag and a few more; the list is in [Actions](33-actions.md)). This page records them all and what was left out. Only one of them was captured, `gameUser/read/announcement` (2026-12-07, see its row); the others are read from the web app code (**verified** against the code, never against the real server) or guessed.

## Favorite pilot and menu pilot

| Action | Body | What changes |
|---|---|---|
| `gameUser/set/favorite` | `userCardId` | `gameUser.favoriteUserCardId` is that pilot's `userCardId` (`js/profile/MyProfile.js`) |
| `gameUser/set/mypage` | `userCardId` | `gameUser.myPageCardId` is the pilot's card id (not the `userCardId`) and `gameUser.myPageCard` its master card, the same object the account is made with (`js/user/ChangeBackground.js`; the card objects of the master list and of `training.json` are equal) |

The game merges whatever the answer holds (`setResponseStorage`), so our answer is the changed `gameUser` object (guess: the real answer was never seen). A `userCardId` the account does not have is refused with a made-up popup text. The game itself blocks the favorite choice for the hero pilot of character 512; we do not check that.

## The other actions (2026-12-06, not tried in the game)

All answer the changed `gameUser` object, again a guess. A request the client would not send gets a popup with a made-up text. The limits are the game's own popups (`js/profile/MyProfile.js`).

| Action | Body | What changes |
|---|---|---|
| `gameUser/set/name` | `name` | `gameUser.name`; 1 to 8 characters |
| `gameUser/set/comment` | `comment` | `gameUser.comment`; up to 60 characters, may be empty |
| `gameUser/set/sex` | `sex` | `gameUser.sex`; `MALE` or `FEMALE` |
| `gameUser/set/birthDay` | `birthMonth`, `birthDay` (both text) | `gameUser.birthMonth` and `birthDay` as numbers; 29 February is allowed, as the popup's day list allows it. The client hides the button after one use; the server does not limit it. `user.birthDay` (text, empty in our accounts) is left alone: its format is unknown |
| `gameUser/set/emblem` | `emblemId` | `gameUser.emblemId`; the account must have the emblem (`userEmblemList`) |
| `gameUser/set/display` | `backgroundGroupId` | `gameUser.backgroundGroupId`; the account must have the group |
| `gameUser/set/bgm` | one `<place>BgmItemId`, the places being `home`, `quest`, `battle`, `gacha`, `arena`, `guild`, `deck`, `training`, `boss` | that key of `gameUser`; the item must be a `BGM` item of the master list. Whether the account must own it is not checked |
| `gameUser/unset/bgm` | one `unset<Place>Bgm: true` | that BGM key becomes `null` (the default; the client tests it for being empty) |
| `gameUser/save/homeKnightmareFrameCustomize` | `homeUserKnightmareFrameCustomizeId1` to `6` | per slot `gameUser.homeUserKnightmareFrameCustomizeIdN` (row id) and `homeKnightmareFrameCustomizeIdN` (master id); a slot the request leaves out becomes `""` and `0`; each part must be the account's |
| `gameUser/read/announcement` | none | `gameUser.announcementViewAt` is now; the client counts the announcements newer than it. **Verified 2026-12-07** (capture `news`): the real answer is the whole `gameUser` with only `announcementViewAt` changed, to the call's time |
| `gameUser/review/accept` | none | `gameUser.userReviewStatus` is `ACCEPTED`, the only value in 198 recorded `gameUser` objects. The gacha result page sends it once, while the status is `NOT_ANSWERED`, and then opens the store's review popup |

## Left out on purpose

- **`gameUser/review/reject`** (decided 2026-12-06). The path is in the client's path table (`js/system/apiPathMapping.js`) and nowhere else: no page calls it, the game program (`Assembly-CSharp.dll`, searched read-only) has only the store-review helper (`StoreReviewHelper`, `ShowStoreReview`, `RequestReview`), and no recording has it. Without a caller we know neither its body nor the status it would store, so building it would be inventing both.
  - **What it might be (your idea, unverified):** a reroll. A special banner would let the player pull for some currency and then accept or reject the result; accepting would keep the pull and rejecting would throw it away, so the player could pull again. The path name speaks against this: it sits in the `review` family next to `review/accept`, which asks for a store review, and the other `review/*` caller sends nothing a gacha would need. If it was meant as a reroll, it would need a banner type we have never recorded, a pull that is held back until the answer, and a refund rule. Check the gacha group list for a banner with such a flag if the idea comes up again.
- **`gameUser/initialize`** belongs to the tutorial: it makes the `gameUser` of a new account and must answer with `TU0401` ([Tutorial flow](41-tutorial-flow.md)). The fixed test account has its `gameUser` already, so the game never sends it. It will be built with "new accounts and the tutorial".

Our implementation is `profile.py`; the tests are `tests/test_profile.py`.
