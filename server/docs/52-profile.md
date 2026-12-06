# Profile settings

The player's profile has 14 `gameUser` actions (name, comment, sex, birthday, emblem, BGM, the pilots shown, the home KMF, the announcement flag and a few more; the list is in [Actions](33-actions.md)). This page records the two that choose pilots, and what is still open. No real call or answer of any of them was captured, so everything here is read from the web app code (**verified** against the code, never against the real server) or guessed.

## Favorite pilot and menu pilot

| Action | Body | What changes |
|---|---|---|
| `gameUser/set/favorite` | `userCardId` | `gameUser.favoriteUserCardId` is that pilot's `userCardId` (`js/profile/MyProfile.js`) |
| `gameUser/set/mypage` | `userCardId` | `gameUser.myPageCardId` is the pilot's card id (not the `userCardId`) and `gameUser.myPageCard` its master card, the same object the account is made with (`js/user/ChangeBackground.js`; the card objects of the master list and of `training.json` are equal) |

The game merges whatever the answer holds (`setResponseStorage`), so our answer is the changed `gameUser` object (guess: the real answer was never seen). A `userCardId` the account does not have is refused with a made-up popup text. The game itself blocks the favorite choice for the hero pilot of character 512; we do not check that.

## Not built

The other 12 actions (I-068): `set/name`, `set/comment`, `set/sex`, `set/birthDay`, `set/emblem`, `set/bgm`, `unset/bgm`, `set/display`, `save/homeKnightmareFrameCustomize`, `read/announcement`, `review/accept` and `initialize`.

Our implementation is `profile.py`; the tests are `tests/test_profile.py`.
