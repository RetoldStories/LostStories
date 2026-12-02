---
title: Add the in-game shop
type: Feature
state: open
status: Waiting for data
labels: [component:offline-server]
---

Let the player buy items in the shop with in-game currency (`shop/buy`, `money/shop/list`). Nothing of the shop is built: `money/init` and `money/use` (stamina) are the only `money` actions that answer.

The answer formats are not known, so this needs a capture of the shop list and a purchase (contacting the game's server needs your permission). Real-money purchases (`money/buy`, `order`, `cancel`, `dmm/payment` and the native purchase commands) cannot work offline and are out of scope; an offline version would be a store where everything is free, which is a decision for later. Found 2026-12-02 when listing the missing features.

The costume shop (`shopList`, shop 8, 衣装ショップ) sells the 86 pilot costumes (`COSTUME_<costumeId>`, limit 1 each) for `ARENA_MEDAL`, 400 for the first two; a purchase adds a `userCostumeList` row ([I-059](059-pilot-costumes.md)). The shop's prices and limits are in the master list, so the logic can be written before a capture; the capture would confirm the answer format. The fixed user has no medals, and medals come from the arena (not built).
