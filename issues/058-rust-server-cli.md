---
title: Move the server's command line to Rust with clap and inquire
type: Feature
state: open
status: Ready
labels: [component:offline-server, component:build]
---

Soon (your wish, 2026-11-19): replace the server's command line, the part that parses arguments, asks questions and starts things, with a Rust program built on `clap` for the arguments and `inquire` for the interactive prompts. The server itself is not part of this; it stays the Python prototype for now.

Today the command line is `offline_server/cli.py`, built with Cyclopts. It has three commands: `serve` (start the server), `prepare` (build the data the server reads from the local copies) and `certs` (the local CA and the server's certificate). The interactive account setup (issue 057) is the first thing that needs prompts, which is why this comes first.

## What is known

- The Rust toolchain is installed on this PC (cargo 1.100.0, rustc 1.100.0, checked 2026-11-19), so no tool install is needed.
- The crates would be `clap` (derive API, argument parsing) and `inquire` (prompts, chosen over `cliclack` in issue 057; to be checked on crates.io). Adding them needs your OK with name, version and source first, as for any package.
- A prompt only runs on a terminal (`std::io::IsTerminal`), and flags always win over prompts, so scripts and services never block.

## Open for later

- What the Rust program does for each command: start the Python server as a child process, call it, or take over a command completely. `prepare` and `certs` hold their logic in Python today (many steps for `prepare`); whether it is ported or called is not decided.
- Where the project lives in the repository (a new folder next to `offline-server/`), and the git rules for it in `CLAUDE.local.md` (the repository tracks only the listed folders).
- How the settings in `server.toml` are read in Rust, and the shared profile format with issue 057.
- Packaging: one binary, and how the Python server is found and started.
- Relation to the server rewrite in another language that the docs plan for later, and to issue 049 (the content folder built by `prepare`) and issue 032 (the local CA).
