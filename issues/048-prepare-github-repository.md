---
title: Prepare the repository for GitHub
type: Task
state: open
status: Waiting on you
labels: [component:docs]
milestone: First public release
old-id: I-28
---

Shelved on 2026-11-17. The repository is not ready to be published; several decisions are yours first.

Scan of 2026-11-17: personal paths in `server/server.toml` and about ten docs and VM scripts, "Techpriest" in `book.toml`, only made-up account ids, no secrets. The history has your e-mail in every commit and deleted files not yet reviewed (old conversation and analysis pages, `AGENTS.md`, 26 one-off scripts). The CRIWARE key and quoted game text are in the docs.

Your decisions: push the history as is, rewrite it, or start with one fresh commit; the author e-mail; the licence for code and docs; the key and game text (keep, remove, or a private repo). Then a root README with a disclaimer, and creating the GitHub issues from this folder. See `docs/project/91-backup-and-privacy.md`.

Progress of 2026-12-03: the repository is at `https://github.com/RetoldStories/LostStories` (public; `main` pushed, and the 64 issues created with numbers equal to the file numbers, `I-061` as a closed placeholder). Done: the history was rewritten (all commits now by `Techpriest <techpriest@retold-stories.dev>`, personal paths and the old name replaced by `<user>`, `<repo>` and `D:\Games`); `server/server.toml` is now your own ignored copy of `server/server.example.toml`; `README.md` (step by step for non-programmers), `LICENSE` (MIT) and `CONTRIBUTING.md` are written. Still open: you create the custom issue types Question, Capture and Decision in the organization settings (the API needs the `admin:org` scope); until then the 15 affected issues carry the labels `type:question`, `type:capture` and `type:decision`, to be replaced by the types. The project board and the Status and Priority fields are not set up either.

Decided 2026-12-03: the CRIWARE key and the short quotes of game text in the docs (about 2,200 Japanese characters, mostly the game's name in paths; one sample dialogue line, UI labels, item and goal names) stay in the repository. The README says the MIT license does not cover the game or its text. Still open: a look at the 57 files deleted in the history, the issue forms under `.github/ISSUE_TEMPLATE/`, and creating the GitHub issues from `issues/`.
