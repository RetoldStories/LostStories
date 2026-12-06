# Our server: design and status

The pages 30 to 35 in this folder describe what the real server does. This page describes our server: what it does, the decisions behind it, and its state. The current implementation is a Python prototype in `server/prototype/src/offline_server/`, meant to be rewritten in another language later; **this page stays language-neutral, the prototype's details are in its module docstrings** (where to look: [below](#the-prototype)).

## Status

- **Built:** static files, boot routes, page data replay, and **login** (2026-11-13): accounts in a store, `user/create`, `user` on every page for a known account.
- **Built 2026-11-14: the generic action handling** ([below](#actions)): per-account rows in the store, handlers by path, one transaction per action, answers with only the changed rows.
- **Built 2026-11-15: the fixed user** ([below](#fixed-user)) and **pages read account models from the store.** Goal: reach the main menu with a ready-made account first; creating new accounts and the tutorial come last (your decision, 2026-11-15).
- **Screens built on it (2026-11-15):** training, gacha, exchange, present box, decks, `money/init` ([Training](42-training.md), [Gacha](43-gacha.md), [Present box](44-presents.md), [Deck formation](45-decks.md)).
- **Built 2026-11-16: stamina** (`item/use` with pizza, `money/use` with Sakuradite, the 6-minute refill on every page that reads `userStatusList`; [Actions](33-actions.md#quests-and-battles-as-captured-2026-11-14-to-16)). Battles charge it at `battle/end` ([Battles](47-battles.md)). Not tested in the game yet.
- **Time zone (since 2026-11-16):** every server time is Japan time (`+09:00`), as on the real server. The client relies on it: some screens take the date part of a server time and add `T00:00:00+09:00` to get today's start, others show times in the PC's own time zone. Daily resets are at 0:00 Japan time (16:00 CET, 17:00 CEST). On a device set to another time zone the game therefore shows mixed times; on a device set to Japan time it is consistent (the user's observation with the real server, 2026-11-16). The test VM can run on Japan time for tests of daily resets.
- **Built 2026-11-17: quests** without battles ([Quests](46-quests.md)): quest and chapter rows, main story quests opening by their conditions, story episodes (`quest/story/end`), the quest pages' fields. The fixed user starts cleared up to a quest set in the rules. Not tested in the game yet.
- **Built 2026-11-18: battles** ([Battles](47-battles.md)): `battle/start`, `battle/end`, `battle/skip` for main story quests with a captured battle (today 2); the deck's battle data is built from the account and the master lists, checked against the captures. Stamina, experience, drops and clear rewards are paid. Not tested in the game yet.
- **Not built:** battles of quests without a captured battle (I-034), most other actions, the tutorial.
- **Tested with the real game** in the test VM ([Testing in a Hyper-V VM](../../docs/server/42-testing-in-a-vm.md)): boot, login and prologue on both routes (2026-11-13/14). With the fixed user, the main menu, profile, training, gacha, exchange, present box and decks work (2026-11-15). A new account still loops after the prologue at `tutorial/start`. Over HTTPS: TLS 1.3, a client without our CA is rejected.

## Routes

| Route | What our server does |
|---|---|
| `/ab/release/latest/StandaloneWindows64/*` | Boot files: hash files, catalogs, `filelist.json`, raw files (GET and HEAD) |
| `/web/*` | The complete web app from the local folders |
| `GET /api/page/<Page>?value=a,b,c` | One JSON object with the requested models. Master lists replayed from the saved master data. Account models from the store for the request's account: `user` and `gameUser` **left out while the account has none**, so a new client creates an account; other objects `{}` and lists `[]` when empty. `MyPage` also carries `gameUser` unasked, as the real one does. Page fields that are no models (`eventList`, `presentCount`, `roomId`, ...) are answered empty for now (your decision, 2026-11-15). **Login bonus fields are left out, never sent empty** (verified 2026-11-15): `MyPage` opens a bonus popup for every bonus list that is present (`loginBonusList`, `loginBonusComebackList`, `loginBonusStartDashList`, `loginBonusCampaignList`, `charaBirthdayLoginBonusList`, `receivedLoginBonusCampaignLotteryList`, also `gachaAdvList`, `birthdayItemId`), and `[]` counts as present in JavaScript. An empty `loginBonusList` gave a black screen in the VM; the real answer of 2026-11-14 leaves out every bonus that is not due. Other models: empty placeholders |
| `POST /api/user/create` | Stores a new account and returns its `user` ([below](#account-lifecycle)) |
| `POST /api/<action>` | A handled action for the request's account ([below](#actions)) |
| `POST /api/system/logger` | The client's own error reports (`{"error": "<text> page:<page>"}`), logged |
| `POST /cgls/log` | Not a game route: the game's log from our BepInEx plugin, written to its own log file; answers `204`, `413` over 8 MB ([BepInEx and our plugins](../../docs/tooling/53-bepinex.md#log-forwarding)) |
| all API answers | Carry `resultCode: "success"` and `currentTime` first (the client only checks for `error` and `maintenance`) |
| everything else | `200 {}`, logged |

**The request's account** is the one in the `X-User-Identity` header, or the fixed account when the fixed user is on.

**Logging:** one line per request (method, path, status, duration). **Never logged:** headers, request bodies (except the client's own error text), tokens, account ids.

## Goal: the usual way (your decision, 2026-11-09)

A new account starts empty, plays the tutorial, and is stored. Every later start loads the stored account. (For now the fixed user comes first, see [Status](#status).)

### Store

Two kinds of records per account:

- **The account:** keyed by its `snsUserId` (the id the client sends back in `X-User-Identity`), holding the `user` model; `tutorialId` null means the tutorial is finished.
- **Its rows:** every other per-account model, keyed by account, model name and the model's unique key, the field the client merges by ([Actions and state updates](33-actions.md)). Object models such as `gameUser` have one row each.

The prototype keeps **one JSON file per account** in the database's folder `accounts/` (default `data/accounts/<snsUserId>.json`, since 2026-11-16; before, one sqlite file; see [Database and game rules](#database-and-game-rules)). The file holds `objects` (the object models by name, `user` included) and `rows` (per collection model, the rows under their unique key as text, in the order first stored), all in wire form, so it can be read and edited by hand; the server reads a file again when it changed on disk. Each action rewrites the file through a temporary file, so a failed write never leaves half an account. Only account ids of letters, digits and dashes name a file. The server does not read the old sqlite file. Its accounts were copied once into JSON files by a one-off script (2026-11-16; verified 2026-11-17: all 321 items equal, the user, 2 objects and 316 rows of the fixed user, and two old test accounts); `data/server.sqlite3` is kept as it was.

### Database and game rules

Since 2026-11-17 the server keeps its data in **one database, set in `[database]`** of `server.toml` (`kind`, `path`; default `files` in `data/`, which git ignores). It is an **overlay**: it holds only what differs from the defaults or exists nowhere locally, so an empty database means "play by the defaults" (your decision, 2026-11-17). The server reaches it through one interface, so the storage can change (files today, SQL later) without touching the screens' code. With `kind = "files"`:

- `accounts/<snsUserId>.json`: the accounts (above).
- `rules/<topic>.toml`: changed rule values only. A change names just the values it changes; tables are merged key by key, any other value (a list, say) replaces the default whole. Example: `rules/stamina.toml` with `money_daily_limit = 50`.
- `pilots/<cardId>.toml` and `kmfs/<knightmareFrameCustomizeId>.toml`: changed fields of one pilot (`cardList`) or KMF variant (`knightmareFrameCustomizeList`, the list with the battle values), e.g. `hp = 1200`. The server applies them wherever it uses or sends those lists (pages, gacha, training, the fixed user). Only fields holding a single value can be changed, with a value of the game's type; unknown ids and fields are refused, and a change equal to the game's value is logged as a warning (after a game patch, say). New pilots or KMFs cannot be added: their art and models are in the client's asset bundles.

**The defaults** are read-only: the game's data saved locally (the master lists, `gacha.json`, `training.json`) and the **default rules in `[content] rules`** (`server/rules/`, tracked), one TOML file per topic, each value with a comment on where it comes from:

- `gacha.toml`: the rarity rates of banners without captured rates (normal, the guaranteed tenth card, ★4 tickets; per mille, adding up to 1000), the pick-up rate, the limit break per duplicate, the promotion chance of the pull animation, bonus KMFs of pilots without a captured one (`bonus_kmfs`: Kallen's Bors), and our own banners (test banner 9001 with its exchange offers).
- `training.toml`: the odds and the experience factor of each training result.
- `stamina.toml`: the refill step, the pizza values and the Sakuradite refill (cost, minimum, daily limit).
- `battle.toml`: the drop chance per enemy, the skip and drop boost items, the bond points per battle.
- `fixed-user.toml`: the fixed user's starting data. It is used only when the account is made, so run `cgls-manager user reset` (server stopped) after a change; it makes the account again with these values.
- `battle.toml`: the drop chance per enemy, the skip and drop boost items, the bond points per battle, the daily quest drops and the price of an extra daily clear.
- `login.toml`: the order of the weekly login bonus tables.
- `cards.toml`: the experience of each experience item, the trust points, the item rockets convert into and the attribute rank needs.
- `fixed-user.toml`: the fixed user's starting data. It is used only when the account is made, so start with `--reset-fixed-user` after a change.

Every rule must be in the default files; the code has no defaults (your decision, 2026-11-17). An unknown or missing key stops the server at start, naming the file and key. Default files and changes are **read again when one changes**, checked once per API request (your decision, 2026-11-17); a broken edit is logged as an error and the previous rules stay. Values that mirror the client's wire format (attribute fields, boost codes, model keys) stay in the code: changing them would break the game, not change a rule. Large uniform tables (drops, enemies, quests) may later be CSV files instead (I-027, [Open issues](../../docs/project/92-issues.md)).

### How the client tells a new account from an existing one

Verified from the code on 2026-11-13 (`Zero.Config/UserInfo.cs`, `Zero.Dmm/DmmClientHelper.cs`, `Zero.Common/ApplicationEntryPoint.cs`, `Zero.Web.Command.Data/GetSnsUserId.cs`, `js/common/base.js`, `js/common/ajaxControl.js`, `js/user/TopPage.js`). Confirmed in the VM (2026-11-13): a new client creates an account, a known one is recognised.

**The only signal is the `X-User-Identity` header.** The client never says "I am new". It either sends a known `snsUserId` or sends no header at all. **The server decides** by its answer to the title page.

1. Unity keeps the `snsUserId` in PlayerPrefs, AES-encrypted with a key from the code (`Environment.SnsUserIdKey`). For this game they are in the registry under `HKCU\Software\dmm\ロススト` (verified 2026-11-13).
2. At boot the web app asks Unity for it (`GET_SNS_USER_ID`) and sets `window.g_sns`. With no stored id, the value is empty.
3. Every request carries `X-User-Identity: <g_sns>`, **but only if `g_sns` is not empty**. A new client sends no such header.
4. The title page `GET /api/page/TopPage` answers. `TopPage.js` then checks `user.id` in that answer:
   - **`user.id` present: existing account.** The game continues from `user.tutorialId` (tutorial) or goes to the normal title.
   - **No `user` or no `user.id`: new account.** The client clears its prologue state, posts `user/create` (empty body), stores the returned `user.snsUserId` through Unity (`SAVE_SNS_USER_ID`), and reads it back into `g_sns`.

**When the client forgets its id** (so it acts as new again):

| Case | Code |
|---|---|
| The start arguments are missing or invalid | `DmmClientHelper.Initialize` |
| The `viewer_id` differs from the last start (its hash is stored) | `ApplicationEntryPoint.InitializeAboutDmmAsync` |

So **every offline start must use the same `/viewer_id=`**, or the client drops its account and creates a new one. The identity headers `X-Viewer-Identity` and `X-Onetime-Token` are sent too, but the client does not use them to choose new or existing.

### Account lifecycle

Steps 1 to 3 are built (2026-11-13).

1. No or unknown `X-User-Identity`: no account. The page answers without `user`, so the game plays the prologue and posts `user/create`.
2. `user/create` stores a new account: `snsUserId` a new UUID, `id` a new 26-character ULID-like id, `tutorialId = OP0000`, `platform`, `model` and `os` from the client headers (`X-PlatForm`, `X-Client-Model-Name`, `X-Client-OS-Ver`). **The other fields are guesses** (`chapterId` and `partId` 1, purchase totals 0, dates and `transferId` empty), because the real defaults were never seen.
3. Later requests find the account by `X-User-Identity`. identity headers are accepted as they are.
4. The tutorial runs as in [Tutorial flow](41-tutorial-flow.md) and ends with `tutorialId` null.
5. From then on, pages and actions work on the stored account.

### Requests

- **Pages:** per-account models from the store, master lists from the saved master data.
- **Actions:** see [below](#actions).
- **Starter data** after the tutorial (cards, deck, items, action points, the first chapter): the real values are unknown, so plausible values from the master lists.
- **Debug endpoints are out of scope** (your decision, 2026-11-09). If a debug function helps testing, it is written by hand.

### Fixed user

Built 2026-11-15 for testing past the title (your decision: reach the main menu first, account creation and the tutorial last). When switched on, **every page and action uses one fixed account**, whatever `X-User-Identity` says: `snsUserId` `00000000-0000-4000-8000-000000000001`, tutorial finished, made once on first use. The client's own stored id is ignored, so the VM's game copy needs no reset. When off, accounts work the usual way.

Its data is a **minimal made-up account** from the master lists (your decision, 2026-11-15: a minimal one first, your real account only if that fails): three starter cards at level 1 with their characters and costumes, three KMFs with all their parts (the first by `sortKey` selected), all 17 decks of a real account (`MAIN1` filled, the rest empty), the eight statuses of the real menu (`ACP`, `MAX_ACP`, `BTP`, `MAX_BTP`, `UEP`, `MAX_UEP`, `MAX_FRIEND`, `MAX_DECK`, points guessed), an empty arena entry, one background, the emblem `10000` (the first one, worn as `gameUser.emblemId`), a level-1 rank for each of the six pilot types (`userCardAttributeRankList`, exp to rank 2 guessed), a `gameUser` (テストユーザー, **rank 20**) with the first card on the menu, main story 2-22 (`102022`) cleared, 10 skip tickets plus 50 each of the bronze training notes, 1,000,000 free gacha currency (Sakuradite), 100 gacha tickets, 10 ★4 tickets ([Gacha](43-gacha.md)) and 10,000 of each shop medal ([Shop](48-shop.md)). Rank 20 and the quest open training rooms 1 and 2 by their real conditions, room 3 stays locked ([Training](42-training.md)). **The client trusts this data:** the profile page (`MyProfileTop`) stayed blank with `emblemId 0` (no such emblem) and an empty rank list, because its template reads both without checks. It also stayed blank because each KMF owned only one part: the client builds a KMF's weapon list only when the account owns **every** part the master list defines for it (one of them `selected`), and the player strength shown on the profile reads it without checks. The real account owns all parts of all 62 KMFs, exactly one selected (capture of 2026-11-14). Verified 2026-11-15 in the code, both fixed; the profile works in the VM (2026-11-15). Everything else (challenges, other items and quests) is empty.

### Actions

Built 2026-11-14. The answer shape follows the client code ([Actions and state updates](33-actions.md)) and the real answers in the capture of 2026-11-14 ([The web app](../../docs/server/36-web-app.md#captures-of-the-games-traffic)). The contract any implementation must keep:

- **One handler per action path** (`POST /api/group/name`). The request body is JSON (`application/JSON`) or text. Unhandled `POST` calls answer `200 {}` and are logged.
- **All or nothing:** an action's changes are written together at its end, and two actions on one account never interleave. A failing action leaves the account unchanged.
- **The answer** has `resultCode` and `currentTime` first, then only the changed objects and rows (lists keyed by model name, objects whole), `deleted: {model: [keys]}` for removed rows, then fields of the action's own (`battle`, `battleResult`, `gachaAnimation`, `userQuestResultId`).
- **Errors** answer HTTP 409 with `resultCode: "error"`, `title` and `errorTxt`; the client shows them in a popup. The real server's status code is unknown; the client shows the popup for any status but 200, 400, 404, 429 and 502 (`ajaxControl.js`). A missing or unknown account is such an error (with the fixed user on, every action works on the fixed account).

## Build order

| # | Step | State |
|---|---|---|
| 1 | Tutorial state machine from the code | Done 2026-11-09 |
| 2 | Store, account lifecycle, generic action handling | Done: login 2026-11-13, actions 2026-11-14 |
| 3 | Tutorial handlers and starter data | Not started |
| 4 | Pages read from the store | Done 2026-11-15 (with the fixed user) |
| 5 | Scripted offline test: new account, tutorial, restart (`127.0.0.1` only) | Not started |
| 6 | Live test with the real game in the test VM | Done 2026-11-13/14 on both routes ([Testing in a Hyper-V VM](../../docs/server/42-testing-in-a-vm.md)); repeat after each step |

## Risks

- The real response bodies are unknown. The client code shows what it reads, not what the server sends.
- The real server may add fields that only its own checks produce.
- Bundle downloads from our server are untested: the VM has the bundle cache, and the bundle downloader keeps its own certificate list ([Boot sequence and transport](31-boot-sequence.md#certificates)). TLS trust of the web view and Unity's requests and the dummy start arguments work (VM, 2026-11-13/14).

## The prototype

Python 3.12, hatch with uv, ruff, and strict type checking with basedpyright: every function has types, and request bodies, rows and answers are the type `Json` ([how to run, lint, type check and test](../../docs/tooling/51-cli.md#our-server-server)). Where its details are documented:

| Topic | Where |
|---|---|
| The command line: `serve` with its options (`--config`, `--host`, `--port`, `--http`, `--log`), `prepare [STEP...]`, `certs [HOST...]` (since 2026-11-18) | `src/offline_server/cli.py` |
| Routes | `src/offline_server/server.py` (module docstring) |
| Model kinds (list or single object), read at start from the web app's `js/common/storageKey.js` in the `[content] web` folders (since 2026-11-18; before, `models.tsv` from `cgls server endpoints`) | `model_kinds` in `src/offline_server/server.py` |
| Building the server's data: the steps, their inputs (`[prepare]`) and outputs (`[content]`) | `src/offline_server/prepare/` (each module's docstring); the cache rules are a copy of the contributor script's, checked by `tests/test_prepare.py` |
| The certificate: local CA and server certificate | `src/offline_server/certs.py`; the CA's risk on players' PCs: I-032 ([Replacing the server](30-replacing-the-server.md#the-local-ca-on-other-peoples-pcs-open-i-32)) |
| Settings | `server.example.toml` (comments; copy it to `server.toml`, which git ignores) and `src/offline_server/config.py` |
| Logging: line format, levels, the game log | `src/offline_server/logs.py` |
| Store tables | `src/offline_server/store.py` |
| Action handlers: registration, the `Action` methods, errors | `src/offline_server/actions.py` |
| The database: layout, kinds | `src/offline_server/database.py`, `[database]` in `server.toml` |
| Game rules: defaults, merging the changes, checks | `src/offline_server/rules.py`, the files in `rules/` (comments) |
| The fixed user's data and how it is picked | `src/offline_server/seed.py`, `rules/fixed-user.toml` |
| Quests: definitions, opening, story episodes, the objects added to answered rows | `src/offline_server/quests.py`, `VIEWS` in `src/offline_server/actions.py` |
| Battles: the actions, drops, rewards; the deck's battle data | `src/offline_server/battles.py`, `src/offline_server/battle_data.py`, `rules/battle.toml` |
| Wire types: `Json`, `Body` and the helpers for reading JSON fields | `src/offline_server/wire.py` |
| Wire models | `src/offline_server/models.py` |
| Tests | `server/prototype/tests/` (each file's docstring); run with `hatch run server:test` |
| Type check | `hatch run server:types` (strict, settings in `server/prototype/pyrightconfig.json`) |
| Requests by hand (VS Code REST Client) | `requests/*.http` (each file's header) |
