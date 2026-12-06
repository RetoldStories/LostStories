# CG: LS - Server Manager

The management command line of the offline server for Code Geass: Lost Stories. It starts the server, builds the data the server reads from local copies, and makes the TLS certificate. The core server itself stays in `../prototype/` (Python); this program only manages it.

It replaces the Python command line `offline-server serve | prepare | certs` one piece at a time (`prepare` is called `bootstrap` in Rust) ([issue 058](../../issues/058-rust-server-cli.md)). Until a command is ported, the Rust program says so and exits with code 2; use the Python original in the meantime.

## Status

| Command | State | Python original |
|---|---|---|
| `serve` | ported 2026-11-20 (launcher; checked on localhost) | `offline-server serve` |
| `bootstrap [STEP...]` | `filelist`, `web-files` and `battles` ported 2026-12-01 (`filelist` byte-identical to Python on the real `raw_data`); the other four steps (`webapp`, `quests`, `training`, `gacha`) are skipped and logged | `offline-server prepare` (renamed in Rust only) |
| `certs [HOST...]` | ported 2026-11-20 (calls `openssl` on PATH as Python does; checked against Python's certificates) | `offline-server certs` |
| `user create\|delete\|list\|show\|manage` | new in Rust (2026-11-20); `create` is step 1 of porting the seeding (the `user` only), `delete` replaces `serve --reset-fixed-user`, `manage` is a stub | `seed.py` (still in the server); the reset option is gone |

Planned next, in order: the shared readers in `cgls-server-common` (web cache, master lists, rules), the four `bootstrap` steps that are still Python (`training`, `quests`, `webapp`, `gacha`), one by one, then interactive prompts (`inquire`) and the account setup of [issue 057](../../issues/057-account-setup-wizard.md). The Python command line is removed only after you have accepted each Rust replacement.

## Names

| What | Name |
|---|---|
| Display name (help text) | CG: LS - Server Manager |
| Cargo package | `cgls-server-manager` |
| Binary | `cgls-manager` |

A Cargo package name cannot contain spaces or a colon, hence the plain package name.

## Build and run

The Rust toolchain is installed on this PC (cargo and rustc 1.100.0, edition 2024). This crate is part of the workspace at the repository root (`../../Cargo.toml`, with the shared crate [`server/common/`](../common/README.md)); run cargo anywhere inside the repository:

```text
cargo build
cargo manager --help
cargo manager bootstrap web-files quests
```

The binary ends up in `../../target/debug/cgls-manager` (`target/` is not tracked).

## Commands and options

The manager reads its own settings file (below), not the server's `server.toml`. The commands that are not ported yet still read `server.toml` in Python.

Three options apply to every command and are accepted before or after it: `--config` (the manager's settings file), `--server-dir` (the server's folder) and `--server-config` (the server's `server.toml`). Each is resolved the same way: the flag, else the settings file, else the default (`server/` in the current folder, or the parent folder; `server.toml` in the server's folder).

- **`serve`**: start the server. Options: `--python`, `--host`, `--port`, `--http` (plain HTTP even if cert and key are set), `--log`.
- **`user`**: manage the accounts in the server's database, the folder named by `[database] path` in the server config (`--server-config`). Only the database kind `files` is supported (`accounts/<id>.json`). Stop the server before changing accounts: it keeps them in memory.
  - **`user create [ACCOUNT]`**: make a new account file with a finished tutorial. Without an id, a random UUID. `--force` replaces an existing account. So far the account holds only its `user` object (checked against Python's `Store.create_user`: equal apart from ids and times); pilots, KMFs, deck, items and story progress follow in later steps, as the Python `seed.py` does today.
  - **`user reset [ACCOUNT]`**: make the seeded test account again, the fixed user by default, and replace the account file if there is one (stop the server first). The seed is a Rust copy of the Python `seed.py`: three pilots, three KMFs with all their parts, the `MAIN1` deck, statuses, items and the story cleared up to the rules' quest, from `rules/fixed-user.toml` and `stamina.toml` (with the database's changes), the master lists (with the database's pilot and KMF changes) and `quests.json`. A test compares it with the Python seed on the real data, and with a database that changes rules, a pilot and a part.
  - **`user delete [ACCOUNT]`**: delete an account's file; without an id, the fixed user, which the server makes again from its rules on its next use. It does not ask: calling the command is the confirmation, so stop the server first. The server itself no longer has a reset option.
  - **`user list`**: a table (`comfy-table`) of every account's name (the game user's, `-` while there is none) and snsUserId.
  - **`user show [ACCOUNT]`**: one account's id, file, creation time, name, tutorial state, objects and row counts; without an id, the fixed user.
  - **`user manage`**: the interactive account menu; a stub for now (exits with a message).
- **`bootstrap [STEP...]`** (Python: `prepare`): build the server's data from local copies only. Without steps, all of them run, in this order: `webapp`, `web-files`, `quests`, `battles`, `training`, `gacha`, `filelist`. With steps, only those run, still in that order. Ported so far: `filelist` (reads every `.info` file under `[content] raw_data`, read-only, and writes `[content] filelist`), `web-files` and `battles`. A step that is not ported (`webapp`, `quests`, `training`, `gacha`) is skipped with a line saying so (exit code 0); the Python `prepare` does it meanwhile.
- **`certs [HOST...]`**: make a local CA (reused if present) and the server's certificate for the given host names and IP addresses; the first is also the common name. Without hosts: `app.lost-stories.net` and the server's own `[server] host` (unless it is a loopback address). It needs `[server] cert` and `key` in the server config and the `openssl` on PATH (Git for Windows has one); the CA, `cgls-ca.crt` and its key, goes next to the certificate and is reused, so only a new CA needs a new import in the VM.

### Settings file

`--config FILE` names the manager's own settings; without it, `cgls-manager.toml` in the current folder is read if it exists. Keys, all optional: `server_dir`, `python`, `server_config`. Flags override the file, and relative paths in the file are taken from the file's folder. The manager reads `server.toml` itself where it needs to (so far `user`, for `[database] path`), with the same model as the server (`cgls-server-common`, checked against Python's `config.py`). See `cgls-manager.example.toml`.

### How `serve` works

It does not contain the server: it starts the Python core server as a child process (`python -m offline_server --config ...`, in the server's folder) and returns its exit code. The server's folder is `--server-dir`, by default `server/` in the current folder, or the parent folder. The Python is `--python`, by default `.venv/server` (the hatch environment) in the repository root; the manager sets `PYTHONPATH` to `prototype/src` there. `--server-config` defaults to `server.toml` there. Relative paths you give (`--server-config`, `--log`) are taken from your current folder.

Ctrl-C reaches both programs through the console. The manager ignores it (`ctrlc` crate) and waits, so the server shuts down on its own and its exit code is returned.

## Known issues

- Exit codes above 255 or negative ones of the server (`serve`) become 1: Windows reports a Ctrl-C end as `0xC000013A`, which does not fit the manager's exit code (checked in the code, not run).

## Tests

```text
cargo test --workspace
cargo clippy --workspace --all-targets
cargo fmt --all --check
```

Tests cover behavior that could really break: the command line definition, the flags passed to the Python server, how the settings file resolves paths, and what `user create` and `user delete` do to the account files, and how `user list` names accounts. `server-common` has tests against real data, skipped when it is missing: every account of the database folder is read into the typed models and written back unchanged; and two against Python, skipped when the server's Python environment is missing: one makes the same new account with Rust and with the Python store and compares them (apart from row id and times), the other loads the real `server.toml` with both and compares every value. `certs` has one that makes a CA and a server certificate with Rust and with Python's `certs.main` and compares what `openssl` reports (names, key usage, extensions), and checks the 397 days; it needs `openssl` on PATH as well. From the first ported `prepare` step on, each step is also compared against the Python output on the real `local/work/` data, skipped when `local/work/` is missing. Plain wrappers and framework behavior (clap, serde) are not tested.

## Dependencies

Each crate is added only with the project owner's OK (name, version, source).

| Crate | Version | Why | Source |
|---|---|---|---|
| `clap` (features `derive`, `cargo`) | 4.6.9 | argument parsing | [crates.io](https://crates.io/crates/clap), [source](https://github.com/clap-rs/clap) |
| `serde` (feature `derive`) | 1.0.229 | read the settings file | [crates.io](https://crates.io/crates/serde), [source](https://github.com/serde-rs/serde) |
| `toml` | 1.2.1 | TOML parser for the settings file | [crates.io](https://crates.io/crates/toml), [source](https://github.com/toml-rs/toml) |
| `jiff` | 1.0.1 | times (Japan time, microseconds), in `cgls-server-common` | [crates.io](https://crates.io/crates/jiff), [source](https://github.com/BurntSushi/jiff) |
| `serde_json` (feature `preserve_order`) | 1.0.154 | the account file, keys kept in order, in `cgls-server-common` | [crates.io](https://crates.io/crates/serde_json), [source](https://github.com/serde-rs/json) |
| `uuid` (feature `v4`) | 1.29.3 | new account ids, and the random bits of row ids, in `cgls-server-common` | [crates.io](https://crates.io/crates/uuid), [source](https://github.com/uuid-rs/uuid) |
| `ctrlc` | 3.5.3 | keep running until the server has stopped on Ctrl-C | [crates.io](https://crates.io/crates/ctrlc), [source](https://github.com/Detegr/rust-ctrlc) |
| `thiserror` | 2.0.21 | error types with readable messages (derive `Error`) | [crates.io](https://crates.io/crates/thiserror), [source](https://github.com/dtolnay/thiserror) |
| `indexmap` (feature `serde`) | 2.14.2 | ordered tables of an account, in `cgls-server-common` | [crates.io](https://crates.io/crates/indexmap), [source](https://github.com/indexmap-rs/indexmap) |
| `nutype` (feature `serde`) | 0.8.0 | validated id types `AccountId` and `RowId` with serde, `FromStr` and `Display`, in `cgls-server-common` | [crates.io](https://crates.io/crates/nutype), [source](https://github.com/greyblake/nutype) |
| `serde_with` | 3.25.0 | missing/null/value fields (`double_option`), `""` as none (`NoneAsEmptyString`), numbers as text keys, in `cgls-server-common` | [crates.io](https://crates.io/crates/serde_with), [source](https://github.com/jonasbb/serde_with) |
| `derive_more` (features `display`, `from_str`) | 2.1.1 | `Display` and `FromStr` of `IntKey`, in `cgls-server-common` | [crates.io](https://crates.io/crates/derive_more), [source](https://github.com/JelteF/derive_more) |
| `brotli-decompressor` | 6.4.1 | undo the brotli compression of cached web responses, for `bootstrap web-files` | [crates.io](https://crates.io/crates/brotli-decompressor), [source](https://github.com/dropbox/rust-brotli-decompressor) |
| `flate2` | 1.1.11 | undo gzip and deflate of cached web responses, and write the gzip copies, for `bootstrap web-files` | [crates.io](https://crates.io/crates/flate2), [source](https://github.com/rust-lang/flate2-rs) |
| `walkdir` | 2.5.1 | walk `raw_data` in sorted order for `bootstrap filelist` | [crates.io](https://crates.io/crates/walkdir), [source](https://github.com/BurntSushi/walkdir) |
| `comfy-table` (no default features) | 8.0.1 | tables such as `user list`, aligned also for wide Japanese characters | [crates.io](https://crates.io/crates/comfy-table), [source](https://github.com/nukesor/comfy-table) |

Versions are set once in the workspace's `Cargo.toml` (`[workspace.dependencies]`). `Cargo.lock` at the repository root is tracked.

## Versioning

[Semantic Versioning](https://semver.org/). `0.x` means unreleased: the command line may change without notice, and such changes are marked in the commit message.
