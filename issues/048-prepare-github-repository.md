---
title: Prepare the repository for GitHub
type: Task
state: closed
labels: [component:docs]
milestone: First public release
old-id: I-28
closed: 2026-12-03
---

Shelved on 2026-11-17. The repository is not ready to be published; several decisions are yours first.

Scan of 2026-11-17: personal paths in `server/server.toml` and about ten docs and VM scripts, "Techpriest" in `book.toml`, only made-up account ids, no secrets. The history has your e-mail in every commit and deleted files not yet reviewed (old conversation and analysis pages, `AGENTS.md`, 26 one-off scripts). The CRIWARE key and quoted game text are in the docs.

Your decisions: push the history as is, rewrite it, or start with one fresh commit; the author e-mail; the licence for code and docs; the key and game text (keep, remove, or a private repo). Then a root README with a disclaimer, and creating the GitHub issues from this folder. See `docs/project/91-backup-and-privacy.md`.

Progress of 2026-12-03: the repository is at `https://github.com/RetoldStories/LostStories` (public; `main` pushed, and the 64 issues created with numbers equal to the file numbers, `I-061` as a closed placeholder). Done: the history was rewritten (all commits now by `Techpriest <techpriest@retold-stories.dev>`, personal paths and the old name replaced by `<user>`, `<repo>` and `D:\Games`); `server/server.toml` is now your own ignored copy of `server/server.example.toml`; `README.md` (step by step for non-programmers), `LICENSE` (MIT) and `CONTRIBUTING.md` are written. The custom issue types Question, Capture and Decision exist (created by you in the organization settings on 2026-12-03) and are set on the 15 issues. The issue forms for a capture request and a decision are in `.github/ISSUE_TEMPLATE/`.

Decided 2026-12-03: the CRIWARE key and the short quotes of game text in the docs (about 2,200 Japanese characters, mostly the game's name in paths; one sample dialogue line, UI labels, item and goal names) stay in the repository. The README says the MIT license does not cover the game or its text. The 57 files deleted in the history were looked at and purged from it.

GitHub setup of 2026-12-03: the description and topics are set and private vulnerability reporting is on (`SECURITY.md` says how to report). CI (`.github/workflows/ci.yml`: rustfmt on nightly, clippy, the Rust and Python tests, ruff, `mdbook build`) was green on the first run. The ruleset `ProtectMain` covers the default branch: no deletion, no force-push, linear history, the checks `rust`, `python` and `docs`, and a pull request (0 approvals); repository admins bypass it, so direct pushes still work for the maintainer. A pull request template exists. Decided: no `CODEOWNERS` file (it would only request reviews and block nothing with one maintainer); the plugin is the first release, `plugin-v0.3.0` (a pre-release, built from `52c675b`; see I-064 for why players still cannot finish the install). `cargo manager certs` keeps using `openssl` (I-032).

Closed 2026-12-03. What was left is not applicable (your decision, 2026-12-03): the project board with its Status and Priority fields (the status stays in each issue file and in the register), deleting the plain-text GitHub token from `hosts.yml` and revoking it, deleting the empty organization team `maintainers`, and moving issue 035 out of First public release. The token stays valid until you revoke it.
