# Gacha

Started 2026-11-15. Audience: whoever builds or rewrites the server. What the gacha (スカウト) expects from the server, from two captures (private): `work/captures/event1740.flows` (2026-11-14: one `RARE10` 10-pull on banner 1804, one free `DAILY` pull) and **`work/captures/gacha1.flows`** (2026-11-15: ten `SELECTABLE10` 10-pulls on banner 1795, split into `work/captures/gacha1/`). **Verified** = seen in a capture or read in the code, **inferred** = fits what was seen, **unknown** = not seen. Our server has no gacha yet.

## In short

- `POST gacha/draw {gachaScheduleId, gachaBeanKind}` draws on a banner (`gachaScheduleId`) with one of its pull kinds (`beanKind`: `SELECTABLE`, `SELECTABLE10`, `RARE10`, `DAILY`, ...) (verified).
- **The cost** is in the banner's pull kind on the `GachaTop` page: `gachaScheduleList[].gachaKindList[]` with `needPointKind` and `needQuantity`. Banner 1795: single pull `MONEY` 300, 10-pull `MONEY` 3,000 (verified).
- **`MONEY` was taken from the item `PRESENTED_MONEY`** (the free premium currency): 3,000 less per 10-pull, answered as that `userItemList` row (verified, 86,020 to 56,020 over ten pulls). How paid currency is used when the free one runs out: unknown.
- **Each 10-pull adds 10 gacha points** on the banner: one `userGachaPointList` row, `point` 10, 20, ... 100 (verified). They are spent in the exchange (`gachaExchangeList`, not captured).

## The answer

| Field | Content |
|---|---|
| `gachaAnimation.cardList` | The pulled cards in order: `cardId`, `rarity` (1 to 4), `attribute`, `heroFlag`, names, `title`. A duplicate carries `limitBreakNum` (15 in every captured duplicate); **a new card carries `isNew: true` and no `limitBreakNum`** (verified) |
| `gachaAnimation.effects` | The animation: `direction1` to `direction4`, `direction2` one `[a, b, c]` per card (the first two equal the card's rarity in the capture; meaning unknown) |
| `userCardList` | **Only for new cards:** the whole card row at level 1, experience 0, `lbCount` 0, `revision` 0, `isNew: true`, stats equal to the master row (verified on card 103028, ★4) |
| `userCardLimitBreakList` | **For duplicates:** `{cardId, quantity, createdAt}`; each duplicate adds **15** to `quantity` (30 for two of the same card in one pull, 45 for three) (verified over ten pulls) |
| `userKnightmareFrameKeyList` | In 7 of 10 pulls: one or two KMF key rows `{knightmareFrameId, quantity, createdAt}`, `quantity` up by 1. Which KMF and how often: unknown |
| `userItemList` | The currency row after paying |
| `userGachaPointList` | The banner's points after the pull |
| `userTotalChallengeList` | Mission progress, sometimes |
| `gameUser` | Only in the `DAILY` pull (it records the free pull's time, inferred) |

After every pull the client opens `GachaAnimation`, then `GachaResult` (pages, verified).

**Not seen yet:** a new card of a **character the account does not have** (it would also need `userCharaList` and the default costume, inferred), a single pull, paid currency, ticket pulls, the exchange, and the drop rates (`gachaScheduleList` holds the banners; the rates were not checked yet).
