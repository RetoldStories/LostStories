---
title: Move the server's command line to Rust with clap and inquire
type: Feature
state: closed
labels: [component:offline-server, component:build]
closed: 2026-12-17
commits: [927a32f, 32d6c84, 7b1f9b4, a042db7, d537dc3, 3919728, 2e119e0, 1940a64, 8567a90]
---

Soon (your wish, 2026-11-19): replace the server's command line, the part that parses arguments, asks questions and starts things, with a Rust program built on `clap` for the arguments and `inquire` for the interactive prompts. The server itself is not part of this; it stays the Python prototype for now.

Today the command line is `offline_server/cli.py`, built with Cyclopts. It has three commands: `serve` (start the server), `prepare` (build the data the server reads from the local copies) and `certs` (the local CA and the server's certificate). The interactive account setup (issue 057) is the first thing that needs prompts, which is why this comes first.

## What is known

- The Rust toolchain is installed on this PC (cargo 1.100.0, rustc 1.100.0, checked 2026-11-19), so no tool install is needed.
- The crates would be `clap` (derive API, argument parsing) and `inquire` (prompts, chosen over `cliclack` in issue 057; to be checked on crates.io). Adding them needs your OK with name, version and source first, as for any package.
- A prompt only runs on a terminal (`std::io::IsTerminal`), and flags always win over prompts, so scripts and services never block.

## Decided (2026-11-19)

- **Scope:** the whole command line moves to Rust (`serve`, `prepare`, `certs` and the prompts); only the core server stays Python. The Rust program is the management tool.
- **`cgls` stays Python (2026-11-30):** this issue replaces only the server's command line. The maintainer's tools in `tools/` (analysis, translation, the VM, contributors, backups) are not ported; the `tools` hatch environment stays, the `server` one goes with the Python prototype.
- **The cache reader stays duplicated (2026-11-30):** `contrib/collect_game_data.py` keeps the original and `offline_server/prepare/webcache.py` its copy, checked by a test. No PyO3 bindings (the contributor script must stay one standalone file) and the server prototype does not import from `contrib/`. The Rust port becomes a further copy, checked against the script the same way.
- **`prepare` is `bootstrap` in Rust only (2026-11-30):** the manager's command is `bootstrap [STEP...]`; the Python command `offline-server prepare`, the `[prepare]` section of `server.toml` and the `offline_server/prepare/` package keep their names until the Python side is removed. The step names do not change.
- **`bootstrap filelist` ported (2026-12-01):** `server/manager/src/bootstrap/filelist.rs` with the runner in `bootstrap.rs`. A test runs the Python original and the Rust step on awkward files and on the real `raw_data` (4,388 records, 0 unreadable) and compares the written files byte for byte. Your decisions: steps that are not ported are skipped and logged (exit code 0), `walkdir` 2.5.1 is added, and the Python `prepare` stays the reference until you accept the Rust step.
- **`bootstrap web-files` ported (2026-12-01):** `bootstrap/web_files.rs` and the cache reader `bootstrap/webcache.rs`. Your decisions: `brotli-decompressor` 6.4.1 and `flate2` 1.1.11 are added. Tests compare it with the Python step on a synthetic cache and on the real cache copies (files, manifest and printed counts identical, also on a second run). You accepted the step on 2026-12-01.
- **`bootstrap battles` ported (2026-12-01):** `bootstrap/battles.rs`, with the shared `bootstrap/json.rs` (Python-style JSON text) and `bootstrap/walk.rs` (Python's Windows path order). Your decisions: no float check, lone surrogates ignored, shared `walk.rs`. Tests compare it with the Python step on a synthetic capture tree and on the real captures (file and printed line identical). You accepted the step on 2026-12-01.
- **`bootstrap gacha`, `training`, `quests`, `webapp` ported (2026-12-05, manager 0.2.0):** `bootstrap/gacha.rs`, `training.rs`, `quests.rs`, `webapp.rs` and `lists.rs` (the contributed list entries), plus `python.rs` (Python's `repr` for the printed lines). Every step has a test that runs the Python original and compares the files and the printed line, on awkward synthetic input and on the real `data/` data (all 45 tests pass; the real-data tests take about 4 minutes in total). New crate, with your OK: `sha2` 0.11.3 (the list checksum of `lists.py`). No other crate; the JS number conversion of `training` and the regex of the Python steps are written by hand. All seven steps are now ported: no step is skipped any more. One deliberate difference: an answer that is JSON but no object (or a quest id that is no integer) is skipped, where Python stops with an error. The Python `training.py` got the same guard for answers that are JSON `null` (found by the real data).
- **`bootstrap challenges` ported (2026-12-06):** `bootstrap/challenges.rs` (the mission definitions of the `user*ChallengeList` rows), with the answer readers of `quests.rs` shared (`each_cache_answer`, `each_capture_answer`). Tests compare it with the Python step on awkward input and on the real data (file and printed line identical). Also fixed the Rust `quests` step to skip a battle's `questData`, as the Python one does since 7bc6697.
- **`user reset` built (2026-12-06):** `server/manager/src/seed.rs` is a copy of the Python `seed.py` (your decisions: the command is `user reset`, it reads the same `server/rules/fixed-user.toml` and `stamina.toml` with the database's changes, code is duplicated, not shared). Tests compare the account with the Python seed on the real data and on a database with changed rules, a pilot and a KMF part (ids and times normalised). The rows are written untyped (`rows.other`): the typed `Rows` of `server/common` has no `camelCase` rename, so its typed tables never match a real file; fixing that would make reads strict against rows with newer fields (colours, development), so it is left for the repository split. The Python server still seeds the fixed user on first use. `user list` showed every name as unreadable (it read the accounts folder twice); fixed.
- **`bootstrap expeditions` ported (2026-12-06):** `bootstrap/expeditions.rs` (the area objects of `userExpeditionAreaList`), with the same readers and tests as `challenges` (file and printed line identical to the Python step on awkward input and on the real data: 30 areas). With it every `bootstrap` step is in Rust.
- **Name and place:** the folder is `server/manager/`; the program's display name is "CG: LS - Server Manager" (a crate name cannot hold spaces or a colon, so the package gets a plain name).
- **Step by step:** one small change per commit, each checked by you before the next. Every ported piece runs next to its Python original on the real `data/` data and must give the same output (scripted checks, skipped without `data/`). The Python original stays until you accept its Rust replacement.
- **Order:** skeleton with `clap`; `serve` as a launcher of the Python core server; reading `server.toml`; `certs`; the `prepare` steps one by one (`filelist`, `web_files`, `battles`, `lists`, `training`, `quests`, `webapp`, `gacha`, then the cache reader and the runner); prompts with `inquire` (the wizard of issue 057 last); removal of the Python command line and Cyclopts.
- `Cargo.lock` is committed, `target/` ignored. Each crate needs your OK first (name, version, source).
- **`certs` keeps calling `openssl` (2026-12-01):** the Rust `certs` command runs the `openssl` program like the Python original; no `rcgen` or other crate.
- **Accounts (2026-11-20):** the manager owns them as `user create|delete|list|show|manage` (`manage` is a stub for the later interactive menu). The server loses `--reset-fixed-user`, `[login]` and its seeding at the end of the seeding port; the code both share lives in the `server/common/` crate (a Cargo workspace with `server/manager/`).

## Open for later

- How the settings in `server.toml` are read in Rust. (The profile format is tracked in issue 057.)
- Packaging: one binary, and how the Python server is found and started. Deferred (2026-12-01): the offline server will be rewritten in Rust in the end, so packaging is settled then; until then `serve` stays the developer-checkout launcher (`.venv/server`, `--python`).
- Relation to the server rewrite in Rust (decided 2026-12-01: the server itself ends up in Rust too, and the manager stays a separate binary, which also makes updates easier), and to issue 049 (the content folder built by `prepare`) and issue 032 (the local CA).

**Closed 2026-12-17 as superseded:** all data-building steps were ported to Rust, but on 2026-12-08 the data building moved to `cgls` in Python and the Manager is built anew in its own repository with its own command design ([Repository split](../docs/project/96-repository-split.md)). The Rust port stays only as a reference.
