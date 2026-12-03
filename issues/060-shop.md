---
title: Add the in-game shop
type: Feature
state: closed
labels: [component:offline-server]
milestone: Daily content and shop
closed: 2026-12-03
commits: []
---

The shop works now (server 0.8.0, not tried in the game yet): the page `ShopTop` and `shop/buy`, with the 35 captured purchases replayed as a test. Pilots, KMFs and costumes wait in the present box and BGM is an item, as you decided; the fixed user has 10,000 of each shop medal. Spec and what is not built: [Shop](../server/docs/48-shop.md).

The page and the purchase answers are settled by the capture of 2026-12-02 (`ShopTop` and 36 purchases in four shops), written down in [Shop](../server/docs/48-shop.md): the shop list is the saved master list filtered by schedule, a purchase answers the changed `userShopItemList` row and the changed `userItemList` rows, and sets add every reward item. Still unknown: what the weekly and monthly shops do exactly at their reset, and what a real KMF, BGM or costume purchase answers (none was recorded).

Real-money purchases (`money/buy`, `order`, `cancel`, `dmm/payment` and the native purchase commands) cannot work offline and are out of scope; an offline version would be a store where everything is free, which is a decision for later. The shops' medals come from game modes the server does not have, so the fixed user starts with 10,000 of each (your decision, 2026-12-03); how a later offline player gets them is open.

The costume shop (shop 8, 衣装ショップ) sells 57 of the 86 pilot costumes (`COSTUME_<costumeId>`, one each) for 240 to 400 `ARENA_MEDAL`; a purchase adds a `userCostumeList` row ([I-059](059-pilot-costumes.md)). Found 2026-12-02 when listing the missing features.
