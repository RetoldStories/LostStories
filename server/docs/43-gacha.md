# Gacha

- `POST gacha/draw {gachaScheduleId, gachaBeanKind}` draws on a banner (`gachaScheduleId`) with one of its pull kinds (`beanKind`: `SELECTABLE`, `SELECTABLE10`, `RARE10`, `DAILY`, ...) (verified).
- **The cost** is in the banner's pull kind on the `GachaTop` page: `gachaScheduleList[].gachaKindList[]` with `needPointKind` and `needQuantity`. Banner 1795: single pull `MONEY` 300, 10-pull `MONEY` 3,000 (verified).
- **`MONEY` was taken from the item `PRESENTED_MONEY`** (the free premium currency): 3,000 less per 10-pull, answered as that `userItemList` row (verified, 86,020 to 56,020 over ten pulls). How paid currency is used when the free one runs out: unknown.
- **Each 10-pull adds 10 gacha points** on the banner: one `userGachaPointList` row, `point` 10, 20, ... 100 (verified). They are spent in the exchange (`gachaExchangeList`, not captured).

What the gacha (スカウト) expects from the server is taken from three captures (private): `local/work/captures/event1740.flows` (2026-11-14: one `RARE10` 10-pull on banner 1804, one free `DAILY` pull), **`local/work/captures/gacha1.flows`** (2026-11-15: ten `SELECTABLE10` 10-pulls on banner 1795, split into `local/work/captures/gacha1/`) and **`local/work/captures/gacha-rates.flows`** (2026-11-15: the rates popup of banners 1804, 1795, 1005, 1004 and 1001, no pulls, split into `local/work/captures/gacha-rates/`). **Verified** = seen in a capture or read in the code, **inferred** = fits what was seen, **unknown** = not seen. Our server's version: [below](#our-server).

## The answer

| Field | Content |
|---|---|
| `gachaAnimation.cardList` | The pulled cards in order: `cardId`, `rarity` (1 to 4), `attribute`, `heroFlag`, names, `title`. A duplicate carries `limitBreakNum` (15 in every captured duplicate); **a new card carries `isNew: true` and no `limitBreakNum`** (verified) |
| `gachaAnimation.effects` | The pull animation (verified in the game code, `Zero.Gacha.GachaEffectsData`, `GachaPieceData`, and on all 100 captured cards): `direction1` the background (1 low, 2 middle, 3 high), `direction2` per card **[start colour, final colour, chess piece]** with colours 1 black, 2 silver, 3 gold, 4 rainbow (final = rarity; 5 of 100 started lower, a promotion) and the piece = the pilot's attribute (1 pawn, 2 knight, 3 rook, 4 bishop, 5 queen, 6 king, 7 star), `direction3` Lelouch's costume (1 uniform, 2 Zero; 2 only in the pull with a ★4), `direction4` his voice (1 to 4) |
| `userCardList` | **Only for new cards:** the whole card row at level 1, experience 0, `lbCount` 0, `revision` 0, `isNew: true`, stats equal to the master row (verified on card 103028, ★4) |
| `userCardLimitBreakList` | **For duplicates:** `{cardId, quantity, createdAt}`; each duplicate adds **15** to `quantity` (30 for two of the same card in one pull, 45 for three) (verified over ten pulls) |
| `userKnightmareFrameKeyList` | **The bonus KMFs of the pulled pilots** (verified 2026-11-15: in all ten pulls the rows are exactly the `knightmareFrameId`s that the rates answer gives the pulled pilots): for a KMF the account owns, its key (コアルミナス, core luminous) row `{knightmareFrameId, quantity, createdAt}` with `quantity` + 1 per pilot. The pull's card entry then has the KMF fields and **`keyNum: 1`**; the result screen says the KMF was converted into its core luminous (verified, `GachaResult.js`). Without `keyNum` it opens the new KMF from `userKnightmareFrameList`. A bonus KMF the account does not own yet: not seen |
| `userItemList` | The currency row after paying |
| `userGachaPointList` | The banner's points after the pull |
| `userTotalChallengeList` | Mission progress, sometimes |
| `gameUser` | Only in the `DAILY` pull (it records the free pull's time, inferred) |

After every pull the client opens `GachaAnimation`, then `GachaResult` (pages, verified).

## Banners and pick-ups

- **The banners** come with the pages `GachaTop` and `GachaResult` as the field `gachaScheduleList` (not a requested model), each with `gachaType` (`SELECTABLE`, `RARE`, ...), `gachaKindList` (pull kinds and costs) and, for selectable banners, `gachaGroupId`, `gachaGroup.value` and `selectableCardList` (verified, `GachaTop.js` and the capture). `GachaTop` also carries `gachaExchangeList` and both pages `userGachaGroupList`.
- **Selectable banners:** the player chooses `gachaGroup.value` pilots (2 on every saved banner, all ★4) from `selectableCardList` with `POST gacha/selectCard {gachaScheduleId, cardIds}`. The choice is stored per gacha group in `userGachaGroupList` (`gachaGroupId`, `cardIds`, counters). Without a choice the pull buttons stay grey (verified, `GachaSelectPilotView.js`, `GachaTop.js`).
- **The new ★4 of the capture (103028) was not one of the two chosen pilots but in the banner's `selectableCardList`** (verified): the ★4 pool of a selectable banner is that list, with the chosen pilots as pick-ups (inferred).
- **Currency on the client:** `MONEY` (paid) is shown apart; `EXTRA_MONEY` + `PRESENTED_MONEY` are the free currency. A `MONEY` pull is allowed when paid + free cover it; `PURCHASED_MONEY` only counts paid (verified, `GachaTop.js`). `money/init` only lists shop products (`commonMoneyInitInfo`) and is not needed for pulls.
- **Ticket banners:** `needPointKind` `ITEM` with `itemId`, e.g. banner 1004 `GACHA_RANK_4_TICKET` (★4 guaranteed), banner 1005 `GACHA_TICKET` (verified, saved master list).
- **Rate-up banners** (`gachaType` `PICKUP`, also `NONSELECTABLE_STEPUP`): no choice; the rate-up pilots are `bonusCardIdList`, which `GachaTop.js` shows as the banner's pick-ups (verified in the code). No such banner is in our data: the saved list and both captures (2026-11-14 and 15) only hold the free event 10-pull 1804 (`FREE`, 20 times, ★3 or better guaranteed), the nine selectable banners and the three standard ones. Its `displayCardIdList` only names the ★4 pilots on the banner art, the same four as standard banner 1001.
- **Rules from the banners' own notes** (`gachaCaution`, in the saved banner list; verified):
  - A 10-pull draws **one card with the "★3 or better" rates** (`displaySpecialLottery1Title` ★3以上確定時) **and nine with the normal rates** (通常). **The guaranteed card is not always last:** in 8 of 17 captured 10-pulls the tenth card was ★1 or ★2, and ★3+ cards appear in every position, so the server shuffles the ten cards (inferred, 2026-11-16).
  - Selectable banners: the rarity rates equal the normal banner's; the chosen pilots have a higher rate than on the normal banner; candidates not chosen have the same rate as any other pilot.
  - A duplicate becomes the pilot's own "rocket" (ロケット, the limit-break material). **Some pilots bring a KMF as a bonus**; a KMF already owned becomes its "core luminous" (コアルミナス), which explains the `userKnightmareFrameKeyList` rows.
  - Exchange points: 1 per single pull, 10 per 10-pull, also on the free daily pull, counted per banner.
- **The rarity mix of the pulls:** the 100 captured cards were ★1 39, ★2 33, ★3 27, ★4 1, and every 10-pull held at least one ★3 or better (verified); both fit the rates below. With the captures of 2026-11-14 and 16 there are 17 10-pulls (170 cards): all 17 hold at least one ★3+ (without a guarantee about 2 would hold none), and 27.1 % of the cards are ★3+ (26.2 % expected with the guarantee, 18 % without).

## Rates and pools (captured 2026-11-15, verified)

The rates popup (スカウト詳細, `template/gacha/GachaProbability.html`) gets everything from `POST gacha/probability {gachaScheduleId}`. The answer:

| Field | Content |
|---|---|
| `gachaDrawList` | Every pilot the banner gives, as the card entries of a pull (`cardId`, `heroFlag`, `rarity`, `jpName`, `enName`, `title`, `attribute`). **Pilots with a bonus KMF also carry** `knightmareFrameId`, `knightmareFrameJpName`, `knightmareFrameEnName`, `firstKnightmareFrameCustomizeId`, `firstKnightmareFrameCustomizeFieldId`, `firstKnightmareFrameCustomizeFieldTypeNo` (528 of 1,027 entries; the popup's KMF column reads them) |
| `gachaProbabilityList[]` | One entry per lottery: `displayName` (`通常`, `★3以上確定時`), `lotteryMap` (rates per rarity in per mille, `CARD_4` ... `CARD_1`), `cardProbabilityList[]` (`gachaResult`, the card entry, and `probability`, a string in percent with five decimals, cut, not rounded: `"0.01796"`) |

**The rates are the same on every captured banner:**

| Lottery | ★4 | ★3 | ★2 | ★1 |
|---|---|---|---|---|
| Normal (`通常`) | 3% | 15% | 40% | 42% |
| ★3 or better (`★3以上確定時`), the 10th card of a 10-pull | 3% | 97% | | |
| ★4 ticket (banner 1004, one lottery) | 100% | | | |

- **Even within a rarity:** every pilot of a rarity has the same rate (a standard ★4 is 3% ÷ 167 = 0.01796%).
- **The standard pool** (banners 1001, 1005, 1804 and 1004 are identical): ★1 9, ★2 19, ★3 **32**, ★4 **167** pilots. Kallen 103048 is not in it.
- **Selectable banner 1795:** ★1 to ★3 as the standard pool, ★4 exactly its 59 `selectableCardList` pilots; **the two chosen pilots get 0.75% each** (half of the 3%), the other 57 share the other 1.5% (0.02631% each).
- Also in the capture: the history, below.

**Not seen yet:** a new card of a **character the account does not have** (it would also need `userCharaList` and the default costume, inferred), a single pull, paid currency, ticket pulls, the exchange, KMF key drops, and the rates of a `PICKUP` banner.

## The history (capture `gacha-rates.flows` of 2026-11-16, verified)

The gacha top's history popup (`GachaHistoryPopupView.js`) loads `GET page/GachaHistory` and shows each entry with its banner image, the pull kind's name and the time. A button on each entry loads `GET gacha/result/<id>` and shows the pull's cards in a second popup.

- **The page** (verified): the quest pages' fields (`campaignList`, `eventList`, `viewIconList`), `gachaHistoryList` and `gachaHistoryCount` (50 in both captured answers, equal to the list's length). The list is newest first. An entry has `id` (a 26-character ULID-like id), `userId`, `gachaScheduleId`, `gachaSchedule` (the whole banner), `gachaBeanKind` (`SELECTABLE10`, `RARE10` and `DAILY` seen), `bonusTimeFlg`, `createdAt` and `reverseCreatedAt`, which is `Long.MAX_VALUE` minus the time in seconds since 1970.
- **50 entries** is the most the real server sent in these answers: the account had pulled on several banners over weeks, so 50 looks like its limit (inferred).
- **`gacha/result/<id>`** answers `gachaAnimation` with `effects` and `cardList`, the same form as a pull's answer (verified for two pulls). The client reads only `gachaScheduleId`, `gachaSchedule.gachaKindList` (the pull kind's name), `gachaSchedule.overrideGachaBannerId` (the banner image), `gachaBeanKind`, `createdAt` and `id` from an entry.

## The exchange (saved data, verified)

`gachaExchangeList` (387 offers in the saved master data): `gachaExchangeId`, `gachaScheduleIds` (the banner, e.g. `"1795"`), `needGachaPoint`, `rewardCodes`, `sortKey`, on newer offers also `startAt`, `endAt`, `gachaGroupId`. Reward codes: 340 pilots (`CARD_<cardId>_1`), 28 KMFs (`KMF_...`), 19 items (`ITEM_<itemId>_<n>`).

- **Selectable banners:** every ★4 pilot of the banner can be taken directly for **200 points** (the real ceiling, 天井); items for 100.
- **Standard banner 1001:** a ★4-guaranteed ticket (`ITEM_GACHA_RANK_4_TICKET_1`) for 100 points.
- The client posts `gacha/exchange {gachaExchangeId, num}`, merges the answer into the account and shows its own result popup (verified, `GachaShopPopupView.js`); the real answer was never captured. The shop lists the offers whose `gachaScheduleIds` contain the banner; the points are the banner's `userGachaPointList` row (`GachaTop.js`). Every saved offer has one reward and one banner.

## From a fan site (appmedia.jp, not verified by us)

Read 2026-11-15. Pages: <https://appmedia.jp/geass_ls/75512809> (ガチャ演出まとめ, 2026-04-06) and <https://appmedia.jp/geass_ls/80381761> (これまでにありがとう選択式ピックアップスカウト, 2026-09-10). The site has no pages on step-ups, bonus KMFs, duplicates or free pulls; <https://appmedia.jp/geass_ls/75517990> is the character ranking, without gacha facts.

- **Rates:** 通常枠 ★4 3%, ★3 15%, ★2 40%, ★1 42%; 星3確定枠 ★4 3%, ★3 97% (75512809). Same as our capture.
- **Exchange:** 1 point per pull; "200 points buy a ★4-guaranteed gacha ticket, the practical ceiling" (75512809). Our saved data has the ticket at 100 points and the ★4 pilots at 200 (above), so the site's 200 probably means the pilot exchange or an older price.
- **Points are per banner, and when a banner ends its points turn into the same number of skip tickets** (スキップチケット, 75512809). Not in our data; how the server does it is unknown.
- **Pick-up rates differ per banner:** on the selectable W-pick-up 「これまでにありがとう。選択式ピックアップスカウト」 (2026-09-10 to 10-01) "the chosen pilots drop at 1%, and otherwise only pick-up pilots not chosen drop" (80381761). Banner 1795 gave its chosen pilots 0.75% each, so pick-up rates vary per banner. **Our server uses the site's 1% for every banner without a captured rate** (your decision, 2026-11-15: take the site's rates as correct).
- **A rainbow (虹色) effect means a ★4** (75512809).
- The site's character lists separate 恒常 (permanent), 限定 (limited) and 配布 (given away) pilots; the game data has no such flag.

## Our server

Built 2026-11-15 (`src/offline_server/gacha.py`, tests in `tests/test_gacha.py`), not yet tested in the game.

- **Data:** `offline-server prepare gacha` writes `local/work/server/offline/gacha.json` from the split captures: per captured banner its pool (card ids by rarity) and lotteries (names and rarity rates), and which banner is the standard one (1001). `[content] gacha` points to it. Without it the server falls back to an inferred pool (too big: 73 ★3 and 340 ★4) and the same fixed rates.
- **One model for pulls and the popup:** each banner has lotteries, each a rate per pilot: the rarity rate split evenly over that rarity's pilots, each pick-up at its banner's pick-up rate (captured, else 1% per pilot), the other ★4 sharing the rest. A 10-pull draws nine cards from the first lottery and one from the second, then shuffles the ten (since 2026-11-16, as the real server does); other pulls use the first. `gacha/probability` shows exactly these rates.
- **Checked against the capture:** for banners 1001, 1004, 1005 and 1795 (with the real account's two pick-ups) our `gacha/probability` answer has the same pilots, lotteries and all 1,373 rates as the real one. **Pilot entries too** (since the bonus KMF fields were added, 2026-11-15): all 2,854 entries of the four popups and all 100 of the captured pulls are identical.
- **Banners without a captured popup:** the standard pool and rates; a selectable banner's ★4 are its list (as on 1795); a `PICKUP` banner adds its `bonusCardIdList` to the standard ★4; **pick-ups get 1% each** (the fan site's rate, your decision, 2026-11-15), the other ★4 share the rest of the 3%. `offline-server prepare gacha` stores a captured banner's own pick-up rate (`pickupRate`; 1795: 0.75%), which wins.
- **Pages:** `GachaTop` and `GachaResult` get `gachaScheduleList` (the 12 saved banners and ours), `userGachaGroupList` from the account and, on `GachaTop`, `gachaExchangeList`. Banner 1804 (the free event 10-pull) is newer than the saved banner list and not offered.
- **`gacha/selectCard`:** checks the count and that the pilots are on the banner's list, stores them in `userGachaGroupList`.
- **`gacha/draw`:** checks the banner, the kind and (selectable banners) the choice; pays; draws; answers like the captures: new cards as whole `userCardList` rows (`isNew`), duplicates as +15 `userCardLimitBreakList`, `userGachaPointList` + pulls, `userGachaKindList` `totalCount` + 1, the currency rows, `gachaAnimation` with `cardList` and `effects`. Not enough currency: a popup, nothing changed.
- **Guesses:** `MONEY` is paid from `PRESENTED_MONEY`, then `EXTRA_MONEY`, then `MONEY`; a new card brings its character and default costume if missing; the animation values are drawn in the captured ranges; the pools and rates of banners without a capture (above).
- **Our own test banner 9001** (your decision, 2026-11-15; `house_banners` in `rules/gacha.toml` since 2026-11-17): a `PICKUP` banner with **Kallen, ナイトオブイレヴン (card 103048)** as its limited rate-up, made from standard banner 1001 (its art, costs 300 and 3,000 `MONEY`, listed first). Pool: the captured standard pool, which does not contain 103048, plus her; she gets 1%, the 167 standard ★4 share the other 2% (0.01197% each).
- **Bonus KMFs** (2026-11-15): `offline-server prepare gacha` also stores each captured pilot's bonus KMF (126 pilots; the card master's `combinationKnightmareFrameIdList` does not predict it, only half match its first entry). Pilot entries carry its fields. On a pull, an owned KMF gives +1 core luminous and `keyNum: 1` (verified); a new KMF is added with all its parts, the first by `sortKey` selected, like a new pilot (your decision; not seen). **Pilots outside the captured pools** get theirs from `bonus_kmfs` in `rules/gacha.toml` (cardId = knightmareFrameId, since 2026-11-18); a captured bonus wins. The entry's fields come from the master lists: the KMF's names and its first part by `sortKey` with that part's field and field type (a guess: it matches the captured entries of 114 of 126 pilots; the other 12 have the second part). Unknown pilots or KMFs, and KMFs without parts, stop the server at start. **Kallen 103048 brings her ボールス (Bors, KMF 2820)** (your decision, 2026-11-18): the KMF she flies as an enemy (`npcList`, part 282001, its only one); a first pull adds it, every later one gives +1 core luminous, and so does taking her from the exchange, since receiving a pilot from the present box goes the same way. Tested 2026-11-18 in the unit tests (new, then core luminous; a captured bonus wins; bad entries rejected) and on the real master lists (her entry has all six KMF fields); not yet in the game.
- **Exchange** (2026-11-15): `gacha/exchange` checks the offer and the banner's points, spends `needGachaPoint` × `num`, and **puts the reward into the [present box](44-presents.md)** (your decision, 2026-11-15: the real game does so); receiving it there adds items, and pilots and KMFs as in a pull (an owned pilot becomes 15 rockets, an owned KMF core luminous; inferred). The answer holds the changed points. Banner 9001 gets its own offers (your decision): **Kallen 103048 for 200 points** and a ★4 ticket for 100 (ids 900101, 900102).
- **Not built:** step-up pricing (`*_STEPUP`), the free event pull (`FREE`, limited times), the KMF holding limit (the client mentions overflow to the present box).
- **The history** (2026-11-19, I-023; not tried in the game yet): every `gacha/draw` keeps the pull as a hidden row `gachaHistoryList` in the account (stored, never answered as a model): the id, banner, pull kind, times, the card ids and the animation values, about 480 bytes. The newest `history_size` pulls are kept (`rules/gacha.toml`, **default 100, up to 1000**; your decision, 2026-11-19; the real server's 50 is a guess for its limit). `GachaHistory` lists them newest first with the same fields as the real page. Deviations: the entry's banner has only the fields the client reads (its `id`, `gachaKindList` and image override) instead of the whole banner, so a long history stays small (1000 entries are about 630 kB); `userId` is left out (the client does not read it); a pull of a banner or pull kind our data no longer has is not listed (the client could not show it). `GET gacha/result/<id>` answers the stored animation values with the cards made again from their ids, so the entry has no `isNew` or `limitBreakNum` (not in the captured replays' first cards; inferred). An unknown id gets the usual error popup. Untried: how the client copes with 1000 list entries.
- **Fixed user:** 1,000,000 free Sakuradite (`PRESENTED_MONEY`, over 300 10-pulls; your decision, 2026-11-15), 100 `GACHA_TICKET` and 10 `GACHA_RANK_4_TICKET`.

### VM test 2026-11-15

Ten 10-pulls worked (banner 1001, ticket banner 1005, selectable banner 1795 with a pick-up choice). Found and fixed: the animation's chess pieces were random (`direction2[2]`), now the pilot's attribute; the colours are the rarity, **without promotions** (your decision, 2026-11-15; the real server promotes about 5%, `PROMOTION_CHANCE` turns it back on); the game logged `NullReferenceException` in `GachaPiecePickSequence.PlayAsync` twice, probably from that (unverified until the retest). **Not server bugs:** a pull the account cannot afford is stopped by the client before any request (Sakuradite: a popup offering to buy more; items such as tickets: a popup with only Cancel, no error text, verified in `GachaBtnView.js`); the fixed user had no ★4 tickets. A `ResourceException` for `Sprites/Backgrounds/Background_000000` in the gacha top scene: the scene reads the background of each pick-up pilot's intro story `Gacha_<pilot id>` (`GachaTop.cs`), and only `Gacha_000000` is in the local game data, so the id stays 0 (inferred: an intro scene missing from this PC's cache).

Retest 2026-11-15 (20:50, after the fix): five 10-pulls (banner 1001 once, 1795 four times) without the `NullReferenceException`, so the random pieces were probably its cause (verified only on these five). Bonus KMFs work: 6 new KMFs with 20 parts, and +1 core luminous for two pilots whose KMF was already owned. Once the game logged "Error assigning CUBE texture to 2D texture property" (Unity drawing, no server data involved, nothing stopped). Not tried yet: banner 9001, the ticket banners.

Since 2026-11-19 every `gacha/draw` writes one INFO line to the server log (`gacha animation: banner <id> dir1=.. dir3=.. dir4=.. cards <cardId>:<start>><final>/<piece> ...`), so a crash of the animation (I-040) can be matched to the pull that caused it by time. Server only: the crash itself is in the client (`Player.log` of the VM game copy has the stack trace).

Third test 2026-11-15 (21:05): 18 pulls on banner 9001 and the exchange worked. The `NullReferenceException` in `GachaPiecePickSequence.PlayAsync` came once more (1 in 18), so the random pieces were not its only cause; our animation values now follow the real format, and the method fails after the pieces are placed, around the timeline's duration, so a client timing issue (for example skipping early) is likely (inferred, not checked). The gacha screen asked for `image/gacha/title/attention_scout_9001.webp` (404); our banners now get their template banner's images (`gacha.web_alias`). Once, right after a server restart with the game still open, the web page reported `Cannot read property 'toJSON' of undefined` on `MyPage`; a fresh `MyPage` worked.
