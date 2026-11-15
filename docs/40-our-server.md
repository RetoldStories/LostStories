# Our server: design and status

Updated 2026-11-15. Audience: you and Claude. Related: [Tutorial flow](41-tutorial-flow.md), [Replacing the server](30-replacing-the-server.md), [Account models](32-account-models.md), [Actions and state updates](33-actions.md), [Our CLI and scripts](51-cli.md).

The server we are building lives in `offline-server/` (Python; hatch with uv as installer, `uv.lock`, ruff; commands in [Our CLI and scripts](51-cli.md#our-server-offline-server)). The pages 40 to 46 describe the real server; this page describes ours.

## Status

- **Built:** static files, boot routes, page data replay, and **login** (2026-11-13): the sqlite store with accounts, `user/create`, and `user` on every page for a known account. Tested with a script on `127.0.0.1` only.
- **Built 2026-11-14: the generic action helper** (`src/offline_server/actions.py`, [below](#actions)): per-account rows in the store, handlers registered by path, one transaction per action, answers with only the changed rows. Tested with unit tests (`tests/test_actions.py`). No real action uses it yet.
- **Built 2026-11-15: the fixed user** ([below](#fixed-user)) and **pages read account models from the store.** Goal: reach the main menu with a ready-made account first; creating new accounts and the tutorial come last (your decision, 2026-11-15). Not tested in the game yet.
- **Not built:** the action handlers themselves, the tutorial.
- **Tested with the real game** in the test VM (route A, 2026-11-13): boot, login and prologue work, then the client loops at `tutorial/start` ([Testing in a Hyper-V VM](42-testing-in-a-vm.md)).

| Route | What it does today |
|---|---|
| `/ab/release/latest/StandaloneWindows64/*` | Boot files: hash files, catalogs, `filelist.json`, raw files (GET and HEAD) |
| `/web/*` | The complete web app from the local folders |
| `/api/page/<Page>` | Master lists from `work/webapp/master`. Account models from the store for the account (`X-User-Identity`, or the fixed user): `user` and `gameUser` left out while missing (so a new client creates an account), other objects `{}` and lists `[]` when empty. `MyPage` also carries `gameUser` unasked, as the real one does. Page fields that are no models (`eventList`, `loginBonusList`, `presentCount`, ...) are answered empty (`PAGE_EXTRAS`, your decision 2026-11-15). Other models are empty placeholders |
| `POST /api/user/create` | Stores a new account and returns its `user` |
| `POST /api/<action>` | An action registered in `actions.py` (none yet besides the tests), for the account in `X-User-Identity` ([Actions](#actions)) |
| `POST /api/system/logger` | The client's own error reports, logged (see Logging below) |
| `POST /cgls/log` | The game's log from our BepInEx plugin, written to `data/game.log` (see Logging below). Not a game route |
| all API answers | Carry `currentTime` and `resultCode: "success"` (the client only checks for `error` and `maintenance`) |
| everything else | `200 {}`, logged |

**Run** from `offline-server/`: `hatch run offline-server`. All settings come from `offline-server/server.toml` (since 2026-11-13; `--config` for another file). Relative paths in it are resolved against the file's folder. The command line only overrides: `--host`, `--port`, `--log`, and `--http` (plain HTTP although the file names a certificate).

| Section | Keys |
|---|---|
| `[server]` | `host`, `port`, `cert` and `key` (both or neither; then HTTPS), `db` |
| `[logging]` | `file` (default `data/server.log`, `""` for none), `console_level` (default `INFO`), `file_level` (default `DEBUG`), `rotation` (`10 MB`), `retention` (10 files), `json_lines`, `game_file` (default `data/game.log`, `""` for none) |
| `[content]` | `web` (list of web app folders, searched in order), `master`, `models`, `addressables`, `filelist`, `raw_data` |
| `[login]` | `fixed_user` (2026-11-15, **on** in `server.toml`): every request gets the **fixed account**, whatever `X-User-Identity` says ([Fixed user](#fixed-user)). `false`: normal accounts (new client, `user/create`, tutorial). Replaces the earlier `always_user` |

Unknown keys or sections are rejected at start.

**Logging** (2026-11-13, `src/offline_server/logs.py`): always to the console and, unless switched off, to the log file (rotated, UTF-8, text or JSON lines). One line per request: method, path, status, duration, details (`account=known|default|none` and placeholder count for pages, `unhandled=yes`), and in the file also the client address. Levels:

| Level | What |
|---|---|
| DEBUG | Static files and downloads (file only by default) |
| INFO | API calls, start-up (config file, log file, listen address) |
| WARNING | Unhandled calls, 404s, failed TLS handshakes, and **the client's own error reports**: `POST system/logger` carries `{"error": "<text> page:<page>"}`, logged as `client error report: <text>` (cut at 2,000 characters) |

**The game's own log** (2026-11-14): our BepInEx plugin posts it to `POST /cgls/log` (format in [Our BepInEx plugin](53-our-bepinex-plugin.md#log-forwarding)). The server writes every entry to `game_file` with the game's time, level and source (BepInEx levels mapped: Fatal to CRITICAL, Message and Info to INFO). The game's errors also go to the console and the server log, marked `game:`. Answers `204`; bodies over 8 MB get `413`. Connections that end without any request are logged at DEBUG (`connection closed without a request`), e.g. a client that rejected our certificate after the handshake. Tested 2026-11-14 with a sample batch over local HTTP.
| ERROR | A request that failed inside the server, with traceback (no local variable values), answered with 500 |

Never logged: headers, other request bodies, tokens, account ids. The file as checked in serves the test VM (`192.168.250.1:443`, TLS). Local tests: `hatch run offline-server --host 127.0.0.1 --port 18080 --http`.

**For the test VM** (route A, [Testing in a Hyper-V VM](42-testing-in-a-vm.md)) `server.toml` sets `192.168.250.1:443` with the certificates from `cgls server certs`. Tested 2026-11-13 on this PC: TLS 1.3, login over HTTPS, a client without our CA is rejected, listening on `192.168.250.1` works.

The store is `data/server.sqlite3` below `offline-server/` (`[server] db`). `offline-server/data/` is in `.gitignore`.

**Testing by hand:** `offline-server/requests/*.http` holds requests for the VS Code extension REST Client (`humao.rest-client`). `login.http` runs the login flow: new client, `user/create`, known id, unknown id. Requests 3 and 5 reuse the `snsUserId` from request 2, so send 2 first. The port in `@base` must match `--port`.

## Goal: the usual way (your decision, 2026-11-09)

A new account starts empty, plays the tutorial, and is stored in sqlite. Every later start loads the stored account.

### Store

One sqlite file, `offline-server/data/server.sqlite3` (`src/offline_server/store.py`):

| Table | Columns | Purpose |
|---|---|---|
| `accounts` | `sns_user_id` (key), `viewer_id`, `created_at`, `user_json` | One row per account; the `user` model with `tutorialId` (null means finished) |
| `account_rows` (2026-11-14) | `sns_user_id`, `model`, `row_key`, `row_json` (key: the first three) | Every other per-account model. Collection rows under their unique key, the field the client merges by ([Actions and state updates](33-actions.md)); object models such as `gameUser` under the empty key |

### How the client tells a new account from an existing one

Verified from the code on 2026-11-13 (`Zero.Config/UserInfo.cs`, `Zero.Dmm/DmmClientHelper.cs`, `Zero.Common/ApplicationEntryPoint.cs`, `Zero.Web.Command.Data/GetSnsUserId.cs`, `js/common/base.js`, `js/common/ajaxControl.js`, `js/user/TopPage.js`). Not tested in the game.

**The only signal is the `X-User-Identity` header.** The client never says "I am new". It either sends a known `snsUserId` or sends no header at all. **The server decides** by its answer to the title page.

1. Unity keeps the `snsUserId` in PlayerPrefs, AES-encrypted with a key from the code (`Environment.SnsUserIdKey`). Unity's PlayerPrefs live in the Windows registry (Unity's usual place, not checked for this game).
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

**For our server:** a known `X-User-Identity` returns that account's `user` (with `id`). A missing or unknown one returns a title page without `user`, so the client runs `user/create`.

### Account lifecycle

Steps 1 to 3 are built (2026-11-13).

1. No or unknown `X-User-Identity`: no account. The page answers without `user`, so the game plays the prologue and posts `user/create`.
2. `user/create` stores a new account: `snsUserId` a new UUID, `id` a new 26-character ULID-like id, `tutorialId = OP0000`, `platform`, `model` and `os` from the client headers. **The other fields are guesses** (`chapterId` and `partId` 1, purchase totals 0, dates and `transferId` empty), because the real defaults were never seen.
3. Later requests find the account by `X-User-Identity`. identity headers are accepted as they are.
4. The tutorial runs as in [Tutorial flow](41-tutorial-flow.md) and ends with `tutorial_id` null.
5. From then on, pages and actions work on the stored account.

### Requests

- **Pages:** per-account models from the store, master lists from `work/webapp/master`.
- **Actions:** see [below](#actions).
- **Starter data** after the tutorial (cards, deck, items, action points, the first chapter): the real values are unknown, so plausible values from the master lists.
- **Debug endpoints are out of scope** (your decision, 2026-11-09). If a debug function helps testing, it is written by hand.

### Fixed user

Built 2026-11-15 for testing past the title. With `[login] fixed_user = true` every page and action uses one account (`snsUserId` `00000000-0000-4000-8000-000000000001`, tutorial finished), created on first use and filled by `src/offline_server/seed.py` with a **minimal made-up account** from the master lists (your decision, 2026-11-15: try a minimal one first, your real account only if that fails):

| Model | Content |
|---|---|
| `gameUser` | Name テストユーザー, rank 1, sex `MALE`, the first card on the menu (`myPageCard` = its master row), the first KMF part at home, background 1001, dates now or empty |
| `userCardList` | 3 cards at level 1: the first playable card of the first three characters (101001, 102001, 103001), stats from the master row |
| `userCharaList`, `userCostumeList` | Their characters and default costumes |
| `userKnightmareFrameList`, `userKnightmareFrameCustomizeList` | KMFs 1001 to 1003, each with its first part |
| `userDeckList` | `MAIN1` with the three cards and KMFs |
| `userStatusList` | `ACP` 50/50, `BTP` 5/5, `UEP` 0/100, `MAX_FRIEND` 30, `MAX_DECK` 10 (ids from the real menu, values guessed) |
| `userArena`, `userBackgroundGroupList` | An empty arena entry, background 1001 |

Everything else (challenges, items, quests) is empty. The client's own stored account id is ignored, so the VM's game copy needs no reset. After a change to `seed.py`, start once with `hatch run offline-server --reset-fixed-user`, which deletes the fixed account so it is made again.

### Actions

Built 2026-11-14 in `src/offline_server/actions.py`. The answer shape follows the client code ([Actions and state updates](33-actions.md)) and the real answers in the capture of 2026-11-14 ([Web files and request log](36-web-files-and-requests.md#capturing-the-games-traffic-2026-11-14)).

- **A handler** is a function `(act, body)` registered with `@action("group/name")` for `POST /api/group/name`. `body` is the parsed JSON (the client sends `application/JSON`), or the text for a text body. Unregistered `POST` calls still answer `200 {}` and are logged.
- **Through `act` it reads and changes the account:** `get`, `set`, `update` for object models (`user`, `gameUser`), `list`, `find`, `put`, `delete` for collection models (rows must carry the model's key, from the table in `KEYS`), and `act.extra[...]` for fields of the action's own (`battle`, `battleResult`, `gachaAnimation`, `userQuestResultId`). Reads see the action's own changes.
- **One transaction:** the store lock is held for the whole action, and all changes are written at its end. A handler that raises leaves the account unchanged.
- **The answer** has `resultCode` and `currentTime` first (as the real server sends them), then only the changed objects and rows, `deleted: {model: [keys]}` for removed rows (keys with the type the handler gave them), then the extra fields.
- **Errors:** `raise ActionError(title, text)` answers HTTP 409 with `resultCode: "error"`, `title` and `errorTxt`, which the client shows in a popup. The real server's status code is unknown; the client shows the popup for any status but 200, 400, 404, 429 and 502 (`ajaxControl.js`). A missing or unknown account is such an error (with `[login] fixed_user` every action works on the fixed account).
- **Log:** one line per action with the changed model names, never values.

**Tests:** `hatch run python -m unittest discover tests` from `offline-server/` (standard library only; `hatch test` would first download pytest, which needs your OK). 18 tests: `tests/test_actions.py` (answer shape, merging by key, reads, deletion, object models, extra fields, rollback, unknown account, misuse, the HTTP route) and `tests/test_fixed_user.py` (seed, reset, pages with and without the fixed user, with a tiny made-up master folder).

## Build order

| # | Step | State |
|---|---|---|
| 1 | Tutorial state machine from the code | Done 2026-11-09 |
| 2 | sqlite store, account lifecycle, generic action helper | Done: login 2026-11-13, action helper 2026-11-14 |
| 3 | Tutorial handlers and starter data | Not started |
| 4 | Page route reads from the store | Done 2026-11-15 (with the fixed user) |
| 5 | Scripted offline test: new account, tutorial, restart (`127.0.0.1` only) | Not started |
| 6 | Live test with the real game in the test VM | Done 2026-11-13/14 on both routes ([Testing in a Hyper-V VM](42-testing-in-a-vm.md)); repeat after each step |

## Risks

- The real response bodies are unknown. The client code shows what it reads, not what the server sends.
- The real server may add fields that only its own checks produce.
- Bundle downloads from our server are untested: the VM has the bundle cache, and the bundle downloader keeps its own certificate list ([Boot sequence and transport](31-boot-sequence.md#certificates)). TLS trust of the web view and Unity's requests and the dummy start arguments work (VM, 2026-11-13/14).
