# Our offline server: overview and design

Date: 2026-11-09. Audience: you and Claude. This is the start of its own section for **the server we are building** (`offline-server/`). The pages in the "Offline server" section above (40 to 45) analyse the game's real server and client. This section describes our replacement: what exists, how it is meant to work and how far it is.

Related: [Offline server: feasibility](40-offline-server.md), [API analysis](41-api-analysis.md), [Per-account models](43-account-models.md), [Action responses](45-actions-and-battle.md), [Tutorial flow](61-tutorial-flow.md), [Own tool and scripts](31-own-tool.md).

## Result first

- **Goal (your decision, 2026-11-09):** the server works "the usual way". A new account starts empty, is sent through the tutorial, the account data is written to disk (sqlite), and every later start loads the populated account from there.
- **Built:** a read-only prototype (static files, boot routes, page data replay). **Nothing is stored yet.**
- **Not built:** the store, the account lifecycle, the action handlers and the tutorial state machine. The tutorial part is analysed in [Tutorial flow](61-tutorial-flow.md).
- **Not verified live:** nothing has ever been tested against the real game. Everything was tested with `curl` on `127.0.0.1`.

## What exists (prototype, tested with curl on 2026-11-08)

Code: `offline-server/src/offline_server/server.py` (routes) and `models.py` (pydantic models, 7 of 39 per-account models). Three dependencies, all installed on your request: `cyclopts`, `loguru`, `pydantic`. Everything else is the Python standard library. Details and the run command are in [Own tool and scripts](31-own-tool.md).

| Route | What it does today |
|---|---|
| `/ab/release/latest/StandaloneWindows64/*` | Boot files: hash files, both catalogs, `filelist.json`, raw bundles (GET and HEAD) |
| `/web/*` | Static web app from the cache (`work/webapp/app/web`) and the fetched files (`work/fetched/web`). All 180 JS, 138 templates and 69 CSS files are local |
| `/api/page/<Page>` | Replays the master lists. Per-account models are empty placeholders |
| `/api/user/create` | Returns a fixed `snsUserId` |
| everything else | `200 {}`, logged by path |

## Design: the usual way

### 1. Store (sqlite, standard library)

One file, for example `offline-server/data/server.sqlite3`. It holds fake local data only, but it is ignored by git all the same (add it to `.gitignore` when it is created).

| Table | Columns | Purpose |
|---|---|---|
| `accounts` | `sns_user_id` (key), `viewer_id`, `created_at`, `user_json`, `game_user_json`, `tutorial_id` | One row per account. `tutorial_id` null means the tutorial is finished |
| `rows` | `sns_user_id`, `model`, `row_key`, `json` (key: the first three) | All per-account model rows, for example `userCardList` by the card id. The unique key per model is in [Action responses](45-actions-and-battle.md) |

This mirrors how the client works: every response is a set of model rows that the client merges by their unique key.

### 2. Account lifecycle

1. A request with an unknown or missing `X-User-Identity` has no account. The page answers without `user.id`, so the title page shows the start popup, plays the prologue and posts `user/create` (verified, [Per-account models](43-account-models.md)).
2. `user/create` inserts an `accounts` row with a new UUID `snsUserId` and `tutorial_id = OP0000`, and returns it. Unity stores the ID encrypted, and the web app sends it as `X-User-Identity` from then on (verified, [API analysis](41-api-analysis.md)).
3. Every later request maps `X-User-Identity` to the account. Any `X-Viewer-Identity` and `X-Onetime-Token` are accepted (the real checks are unseen).
4. The tutorial runs through the state machine in [Tutorial flow](61-tutorial-flow.md). It ends by setting `tutorial_id` to null.
5. From then on `GET /api/page/<Page>` and all actions work on the stored account. Restarting the server or the game changes nothing.

### 3. Request handling

- **Page route:** for each requested model, per-account models come from `rows` (and from `accounts` for `user` and `gameUser`), master models from `work/webapp/master`. This replaces the empty placeholders.
- **Action route:** a handler gets the account and the payload, changes rows in one transaction, and returns the changed rows plus `currentTime`. One shared helper builds that response for all endpoints (about 100). Only the rules per endpoint differ.
- **Row deletion:** how the real server tells the client to remove a row is unknown. The tutorial does not need it.

### 4. Starter data

At the end of the tutorial the account needs a start state: the cards from the tutorial gacha, a deck, items, statuses (including action points `ACP`) and the first chapter open. The real values are unknown, so the first version uses plausible values from the master lists. This replaces the earlier idea of a separate "populated account generator".

## Scope: debug paths are out of scope

Your decision (2026-11-09): the server does **not** implement the debug endpoints. The real server does not serve the debug web files (HTTP 403 for `css/test/Backdoors.css` and `js/test/Backdoors.js`), so their code cannot be read, and 32 debug endpoints have no caller in the web code at all. If a debug function turns out to be useful while testing (for example to open all quests or reset a count), it is written by hand in our server as a dev helper. The six debug endpoints that the web code does call are named in [Action responses and battle flow](45-actions-and-battle.md): `backdoor/arena/battleCount/reset`, `backdoor/function/open/all`, `backdoor/gachaGroup/delete`, `backdoor/gameUser/initialize`, `backdoor/quest/open/all` and `backdoor/user/unlink`. Their request and response shapes are not known beyond the payload names in `work/offline/endpoints.tsv`.

## Build order and status

| # | Step | State |
|---|---|---|
| 1 | Read the tutorial code and write the state machine | **Done 2026-11-09**, see [Tutorial flow](61-tutorial-flow.md) |
| 2 | sqlite store, account lifecycle and the generic action helper | Not started |
| 3 | Tutorial handlers and the starter data | Not started |
| 4 | Page route reads from the store | Not started |
| 5 | Scripted offline test: new account, tutorial, restart, populated account (curl or Python, `127.0.0.1` only) | Not started |
| 6 | Live test with the real game: hosts entry, local CA, DMM launch | Needs your explicit OK |

## Risks

- **Unknown response bodies.** The client code shows what it reads, not what the server sends. The tutorial pages and actions may need adjustment once a real game talks to the server (step 6).
- **Hidden server checks.** The real server may check DMM tokens, versions or timing in ways that cannot be seen offline. A local server does not need them, but the game may expect fields that only these checks add (unverified).
- **Unity side.** The game was never started against this server. TLS trust, `hosts` entries and the launcher are the open points in [Native commands and transport](44-native-commands.md).
