# Project layout

This page shows where things are in the repository and how to run them. Parts that belong together share a folder, and parts that do not are apart: the server, the maintainer's tools for the game's files, the plugins and the notes. Every command runs from the repository root, `<repo>`.

The repository sits in a project folder next to the project's data (since 2026-12-13, your decision): on the maintainer's PC `G:\Code Geass\legacy\` (this repository) and `G:\Code Geass\data\` (everything large, generated or private, described on [The data folder](../tooling/54-data-folder.md)). The repositories of the planned [repository split](../project/96-repository-split.md) will be further folders next to them. Before, the data was in the repository's own folder `local/`, which Git ignored.

The layout was restructured on 2026-11-30 (branch `restructure-layout`). Before it, the Python server lived in `offline-server/`, the Python tools in `cgls-tools/`, and the Rust crates in `server-cli/` and `server-common/`.

## The folders

| Folder | What is in it |
|---|---|
| `server/` | Everything that replaces the game's server: `manager/` (the Rust management command line `cgls-manager`), `common/` (the Rust code the manager and a later Rust server share), `prototype/` (the Python prototype server, `src/` and `tests/`), the data it reads (`rules/`, `requests/`, `server.toml`, `data/`) and `docs/` (its specification) |
| `tools/` | The maintainer's command line `cgls` (stays Python): analysing the game's files, the translation work, the test VM, contributors, the backup |
| `contrib/` | The contributor program, a standalone folder you can zip for contributors: `collect_game_data.py` with its lock file, `README.txt`, the guided `setup.ps1` and the text of the call for contributions. It holds no maintainer code; `cgls contrib pack` copies it into the package |
| `plugins/` | BepInEx plugins in C#, one folder per plugin |
| `docs/` | This book (mdBook) |
| `issues/` | Every issue as a file, ready for GitHub |
| `book/` | The built book, ignored by Git (`mdbook build`) |

The root also holds the config of each tool, in the tool's own file: `Cargo.toml` (the Rust workspace), `hatch.toml` (the Python environments), `pyproject.toml` (project metadata, which hatch needs to find the project), `ruff.toml`, `rustfmt.toml`, `clippy.toml`, `bacon.toml` and `book.toml`. Hatch writes a lockfile for every environment, `pylock.<environment>.toml`, and they are tracked.

## Running things

| What | Command |
|---|---|
| The Python server | `cargo manager serve` (the manager starts the Python core server) |
| The server's tests and type check | `hatch run server:test`, `hatch run server:types` |
| Lint and format the server | `hatch check code --fix`, `hatch check fmt --fix` |
| The maintainer's tools | `hatch run tools:cgls <group> <command>` |
| Type check of the tools | `hatch run tools:types` |
| The Rust manager | `cargo manager <command>` (an alias for `cargo run -p cgls-server-manager --bin cgls-manager --`) |
| Rust build, tests and format | `cargo build`, `cargo test`, `cargo +nightly fmt` |
| This book | `mdbook build` |

The Python programs are not installed as packages. Each hatch environment has its own dependencies (`server`, `tools`) and finds its source folder through `PYTHONPATH`. The first run of an environment creates it and downloads its packages, so ask before you do that on a new machine. The `server` environment goes away when the Rust workspace replaces the Python prototype server. The maintainer's tools (`cgls`) stay Python, so `hatch.toml`, `pyproject.toml` and the `tools` lockfile stay.
