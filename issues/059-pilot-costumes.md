---
title: Add pilot costumes
type: Feature
state: closed
labels: [component:offline-server]
closed: 2026-12-06
commits: []
---

The costume actions work now (server 0.10.0, not tried in the game yet): `card/costume/dressUp`, `chara/addBookmarkCostume` and `chara/removeBookmarkCostume`, read from the capture of 2026-12-06 and replayed as a test. A costume of another character or one the account does not own is refused. Spec: [Pilot enforcement](../server/docs/50-cards.md#rocket-conversion-and-costumes-verified).

Still open and not part of this issue: how an offline player gets the arena medals that buy the 57 shop costumes (see below).

---

Let the player change a pilot's costume and bookmark costumes. The server stores the owned costumes (`userCostumeList`) and the costume each card wears (`costumeId`), but answers none of the costume actions.

The actions are `card/costume/dressUp`, `chara/addBookmarkCostume` and `chara/removeBookmarkCostume` ([Actions](../server/docs/33-actions.md)). Not yet checked: whether a captured answer of `dressUp` exists. Found 2026-12-02 when listing the missing features.

## How costumes unlock

The master list `costumeList` has 550 costumes in two types (verified in the master list and in `js/costume/CostumeTop.js`, 2026-12-02):

- **`CARD` (464):** owned when the account owns the card whose `defaultCostumeId` is the costume. It follows from `userCardList`, so it needs no action and no capture.
- **`CHARA` (86):** owned when `userCostumeList` has a row for it. Each is an item `COSTUME_<costumeId>` (86 items). The costume shop (`shopList`, shop 8, 衣装ショップ) sells 57 of them for 240 to 400 `ARENA_MEDAL`, limit 1 per account; the other 29 are in no shop (checked 2026-12-03). Buying them is [I-060](060-shop.md).

The fixed user has no `ARENA_MEDAL`, and medals come from the arena, which is not built. Open decision: how an offline player gets medals (a rule that grants them, starting items, or the arena later). Not checked: whether any reward in the master data grants a costume directly.
