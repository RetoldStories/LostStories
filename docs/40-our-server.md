# Our server: design and status

Updated 2026-11-13. Audience: you and Claude. Related: [Tutorial flow](41-tutorial-flow.md), [Replacing the server](30-replacing-the-server.md), [Account models](32-account-models.md), [Actions and state updates](33-actions.md), [Our CLI and scripts](51-cli.md).

The server we are building lives in `offline-server/` (Python; hatch with uv as installer, `uv.lock`, ruff; commands in [Our CLI and scripts](51-cli.md#our-server-offline-server)). The pages 40 to 46 describe the real server; this page describes ours.

## Status

- **Built:** a read-only prototype (static files, boot routes, page data replay). Tested with curl on `127.0.0.1` only.
- **Not built:** the store, the account lifecycle, the action handlers, the tutorial.
- **Never tested with the real game.**

| Route | What it does today |
|---|---|
| `/ab/release/latest/StandaloneWindows64/*` | Boot files: hash files, catalogs, `filelist.json`, raw files (GET and HEAD) |
| `/web/*` | The complete web app from the local folders |
| `/api/page/<Page>` | Master lists from `work/webapp/master`. Per-account models are empty |
| `/api/user/create` | A fixed `snsUserId` |
| everything else | `200 {}`, logged |

Run from `offline-server/`: `hatch run offline-server --web ../work/webapp/app/web --extra ../work/fetched/web --extra ../work/cache-web/web --master ../work/webapp/master --models ../work/offline/models.tsv --addressables "C:/Users/<user>/AppData/LocalLow/dmm/ロススト/com.unity.addressables" --filelist ../work/offline/filelist.json --raw-data "C:/Users/<user>/AppData/LocalLow/dmm/ロススト/raw_data" --port 18080`

## Goal: the usual way (your decision, 2026-11-09)

A new account starts empty, plays the tutorial, and is stored in sqlite. Every later start loads the stored account.

### Store

One sqlite file (`offline-server/data/server.sqlite3`, to be added to `.gitignore`):

| Table | Columns | Purpose |
|---|---|---|
| `accounts` | `sns_user_id` (key), `viewer_id`, `created_at`, `user_json`, `game_user_json`, `tutorial_id` | One row per account. `tutorial_id` null means finished |
| `rows` | `sns_user_id`, `model`, `row_key`, `json` | All per-account rows, keyed like the client keys them ([Actions and state updates](33-actions.md)) |

### Account lifecycle

1. No or unknown `X-User-Identity`: no account. The page answers without `user.id`, so the game plays the prologue and posts `user/create`.
2. `user/create` stores a new account with a new UUID and `tutorial_id = OP0000`.
3. Later requests find the account by `X-User-Identity`. identity headers are accepted as they are.
4. The tutorial runs as in [Tutorial flow](41-tutorial-flow.md) and ends with `tutorial_id` null.
5. From then on, pages and actions work on the stored account.

### Requests

- **Pages:** per-account models from the store, master lists from `work/webapp/master`.
- **Actions:** a handler changes rows in one transaction and returns the changed rows plus `currentTime`. One shared helper builds the response for all of them.
- **Starter data** after the tutorial (cards, deck, items, action points, the first chapter): the real values are unknown, so plausible values from the master lists.
- **Debug endpoints are out of scope** (your decision, 2026-11-09). If a debug function helps testing, it is written by hand.

## Build order

| # | Step | State |
|---|---|---|
| 1 | Tutorial state machine from the code | Done 2026-11-09 |
| 2 | sqlite store, account lifecycle, generic action helper | **Next** |
| 3 | Tutorial handlers and starter data | Not started |
| 4 | Page route reads from the store | Not started |
| 5 | Scripted offline test: new account, tutorial, restart (`127.0.0.1` only) | Not started |
| 6 | Live test with the real game: hosts entry, local certificate, start arguments | Needs your OK |

## Risks

- The real response bodies are unknown. The client code shows what it reads, not what the server sends.
- The real server may add fields that only its own checks produce.
- TLS trust and the launcher are untested ([Boot sequence and transport](31-boot-sequence.md)).
