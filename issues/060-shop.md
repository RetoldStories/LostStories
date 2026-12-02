---
title: Add the in-game shop
type: Feature
state: open
status: Ready
labels: [component:offline-server]
---

Let the player buy items in the shop with in-game currency: serve the shop page (`ShopTop`) and answer `shop/buy`. Nothing of the shop is built yet.

The page and the purchase answers are settled by the capture of 2026-12-02 (`ShopTop` and 36 purchases in four shops), written down in [Shop](../server/docs/48-shop.md): the shop list is the saved master list filtered by schedule, a purchase answers the changed `userShopItemList` row and the changed `userItemList` rows, and sets add every reward item. Still unknown: where bought pilots, KMFs, BGM and costumes go (probably the present box; the capture has no purchase of the last three), and what the weekly and monthly shops do exactly at their reset.

Real-money purchases (`money/buy`, `order`, `cancel`, `dmm/payment` and the native purchase commands) cannot work offline and are out of scope; an offline version would be a store where everything is free, which is a decision for later. The fixed user has none of the shops' currencies (event, arena, expedition, guild and scout medals), which come from game modes the server does not have: how an offline player gets them is open.

The costume shop (shop 8, 衣装ショップ) sells 57 of the 86 pilot costumes (`COSTUME_<costumeId>`, one each) for 240 to 400 `ARENA_MEDAL`; a purchase adds a `userCostumeList` row ([I-059](059-pilot-costumes.md)). Found 2026-12-02 when listing the missing features.
