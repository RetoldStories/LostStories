# Shop

The shop (`ShopTop`) sells items, pilots, KMFs, BGM, rockets and costumes for the currencies of the game: event, scout, arena, expedition and guild medals, tickets and Sakuradite. This page records what the shop expects from the server, as read from the capture of 2026-12-02 and the saved master data. Our server does not answer the shop yet ([I-060](../../issues/060-shop.md)).

Sources: the capture `local/work/captures/shop/` (private; `ShopTop` and 36 `shop/buy` calls, all answered `success`, recorded 2026-12-02 by the user) and `local/work/web/webapp/master/shopList.json`. **Verified** = seen in the capture or the master data, **inferred** = fits what was seen, **unknown** = not seen. Real-money purchases (`money/buy`, `money/order`, `money/cancel`, `money/dmm/payment`) are a different thing and cannot work offline.

## The page

`GET page/ShopTop?value=userCardLimitBreakList,userShopItemList` answers, besides those two models, with `shopList`, `monthlyShopResetAt`, `weeklyShopResetAt`, `eventList`, `campaignList` and `viewIconList` (verified).

- **`shopList` is the saved master list, filtered by schedule (verified).** All 11 shops of the live answer, with all their items, are identical to our `shopList.json`. The only one missing is shop 1116 (the simultaneous-conquest EXTRA shop), whose schedule closed on 2026-11-19, so the real server leaves out shops whose `schedule.closeDate` has passed (inferred; the capture was made on 2026-12-03 JST). Shops 1053, 1117 and 1118 are event shops that run until 2026-12-07 15:00.
- **The shops (verified):** 1 arena medals (weekly), 2 expedition medals (weekly), 3 guild medals (monthly), 4 rockets (no reset, paid with `LIMIT_BREAK_MEDAL`), 5 BGM and 7 KMFs (both paid with `PURCHASED_MONEY`, one purchase each), 6 scout medals (weekly), 8 costumes (57 items, `ARENA_MEDAL`, 240 to 400, one purchase each), 1053, 1117 (weekly) and 1118 (event pilots, one purchase each).
- **Reset times:** `weeklyShopResetAt` `2026-12-06T23:59:59+09:00` (the Sunday night) and `monthlyShopResetAt` `2026-12-31T23:59:59+09:00` (the end of the month) (verified). That the weekly shops start again at Monday 00:00 JST is inferred.
- **An item** has `id`, `shopId`, `shopItemType` (`ITEM`, `SET`, `CARD`, `KMF`), `genericId` or `rewardCode` (a set's rewards as `ITEM_<itemId>_<n>,...`), `num` (the amount), `consumeType`, `needItemId`, `needNumber`, `limitedNumber` (purchases per period, none: unlimited), `schedule`, and for three items an `openConditionGroupList` text ("available once you are in league rank A") (verified). Items with an unmet condition have `opened` false in their user row (three rows of 412 in the capture).
- **`userShopItemList`:** one row per item, `{shopItemId, num, opened, recentExchangedAt, createdAt}`; `num` is how often it was bought in the current period. The page creates the missing rows when it is requested: the new rows have `num` 0 and `createdAt` and `recentExchangedAt` equal to the page's `currentTime`; 412 rows in the capture (verified).

## `shop/buy`

The request is `{shopId, shopItemId, num}` (verified). The answer holds `userShopItemList` with the one changed row and `userItemList` with every changed item row, nothing else (verified on all 36 calls).

- **Paying (verified):** the currency row comes back with the new quantity, `needNumber` × `num` less than before: event pilots 200 each (8,890 to 8,690, then 8,490 and so on, 100 and 50 for cheaper ones), a set of scout-medal items 50 each, the rocket 72.
- **Items and sets (verified):** every reward item comes back as its row with the new quantity. Buying a set twice at once (`num` 2) added exactly twice each reward: chessboard 240 to 690 (2 × 225), stone slab 235 to 495 (2 × 130), crystal geass treasure 24 to 54 (2 × 15), medals 1,780 to 1,680 (2 × 50). A set whose `genericId` is `SKIP_QUEST` (no `rewardCode`) came back as four pilot-ability item rows, so the server expands such a set itself; its contents are in the capture (`36_shop_buy.response.json`).
- **The count (verified):** `num` of the answer is the total bought in the period, added up from the one before (a `num` 2 purchase took 1 to 3). A limited item is bought up to `limitedNumber` (1 for pilots and costumes).
- **Weekly reset on use (inferred):** the page showed `num` 2 for a weekly scout-medal item (limit 3) from the week before; the first purchase answered 1, not 3. So a row bought before the last reset starts again from 0, judged by `recentExchangedAt` against the last reset time, when it is bought.
- **Pilots (unknown where they go):** the 24 pilot purchases (shop 1118, `CARD` items such as `530001`) answer with the medal row only, no `userCardList` or `userCardLimitBreakList`. The reward is probably put in the [present box](44-presents.md), as the gacha exchange does (inferred); the capture has no `PresentList` to check. The same is unknown for KMFs, BGM and costumes: no such purchase was recorded.
- **Costumes (not recorded):** shop 8 sells 57 of the 86 costume items (`COSTUME_<costumeId>`); the other 29 are in no shop. A purchase should add a `userCostumeList` row ([I-059](../../issues/059-pilot-costumes.md)); not seen.

## Our server

Not built. The default plan (inferred, to settle before building): serve `shopList` from the saved master list, filtered by the schedule dates, create the user rows on the page, answer a purchase as above, put pilots, KMFs and costumes where the real server puts them (present box or direct) once that is known, and give the fixed user currencies, because the arena, story and expedition medals come from game modes the server does not have.
