# Deck formation

Started 2026-11-15. Audience: whoever builds or rewrites the server. The deck screen (`DeckFormation`, ユニット編成): which pilots and KMFs go into a deck. Read from the client (`js/deck/DeckFormation.js`) and the captures (`event1740.flows`, `training1.flows`, `gacha1.flows`: two real `DeckFormation` page answers and three real `userDeckList`s). No deck action was captured. **Verified** = read in the code or seen in a capture, **inferred** = what the server must do.

## The page (verified)

`GET page/DeckFormation` asks for its models; the real answers add `eventList`, `campaignList`, `viewIconList`. The navigator decks (`naviDeckList`, `naviDeckCardList`, `naviDeckKnightmareFrameCustomizeList`, suggested decks) are master lists and are saved locally. `userStatusList` is requested with `refresh`, so it always comes fresh.

## Decks (verified)

- **One row per deck** in `userDeckList`, key `deckType`. A real account has 17: `MAIN1` to `MAIN15`, `ARENA`, `MULTI_FRONT`, including empty ones. The client adds an `EXPEDITION` deck itself when needed (copied from `MAIN1`).
- **A row:** `deckType`, `createdAt`, optionally `name`, and per filled slot `userCardIdN` and `userKnightmareFrameIdN` (N = 1 to 10). **Empty slots are left out**, not sent as `null`. On the real account `MAIN1` to `MAIN3` and `ARENA` held 10 pilots each, the rest were empty.
- **Slots per deck:** the status `MAX_DECK` (10 on the real account). A pilot always comes with a KMF; the client warns about half-filled slots before saving.

## Actions (verified bodies; answers inferred)

| Action | Body | Answer |
|---|---|---|
| `POST deck/save` | `{deckType, userCardIdList, userKnightmareFrameIdList}`, the pairs in slot order | The deck's `userDeckList` row |
| `POST deck/saveList` | `{userDeckInfoList: [the same, ...]}`, when several decks changed | Their rows |
| `POST deck/set/name` | `{deckType, name}`, 1 to 10 characters | The row with `name` |

The client merges the rows (`setResponseStorage`), which replaces a row as a whole, so a left-out slot is cleared.

## Our server

Built 2026-11-15 (`src/offline_server/deck.py`, tests in `tests/test_deck.py`), tested in the VM the same day ([below](#vm-test-2026-11-15)).

- **Save and save list:** check the deck type (`MAIN1` to `MAIN15`, `ARENA`, `MULTI_FRONT`, `EXPEDITION`), equal numbers of pilots and KMFs, at most `MAX_DECK`, no pilot or KMF twice, all owned. The slots are replaced; `createdAt` and `name` stay; empty slots are left out. A refusal changes nothing.
- **Name:** 1 to 10 characters.
- **Fixed user:** all 17 decks like a real account, `MAIN1` with its three starter pilots and KMFs, the others empty (2026-11-15).
- **Not checked:** pilot or KMF costs, the same pilot in several decks (allowed), KMFs in storage (`isInStorage`).

### VM test 2026-11-15

Two decks built (MAIN1 and MAIN2, the same 10 pilots with their KMFs, Kallen 103048 among them), saved with one `deck/saveList`; no errors on the server, the page or the game. The account had only `MAIN1` (no reset), so the client counted `MAIN2` to `MAIN15` as changed and sent them all in that save; they were created empty. Not tried yet: reopening the screen, renaming a deck.
