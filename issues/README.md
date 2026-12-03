# Issues

Every issue of the project, one file per issue, in the order it was opened: finished server and plugin work (`closed`), planned work, and open questions and decisions (`open`). Each file starts with a short paragraph that says what the issue is, followed by a longer explanation only when it is needed to understand the issue. For a quick overview of what is open, list the files with `state: open`; the register `docs/project/92-issues.md` shows them grouped by status.

The files are meant to become GitHub issues. Created in file order on an empty repository, GitHub's issue numbers match the file numbers (issues and pull requests share one counter on GitHub, your information 2026-11-19, so create all issues before the first pull request).

## Numbering

An issue's ID is `I-NNN`, with `NNN` the number in its file name: `040-gacha-animation-crash.md` is `I-040`. The number is never changed and never reused. The register's older numbers (`I-1` to `I-35`, used until 2026-11-19) are kept in each file as `old-id` and in the mapping table of the register.

## Header

```
---
title: the issue's title
type: Feature | Bug | Task | Question | Capture | Decision
state: open | closed
status: (open issues only) Backlog | Ready | Waiting on you | Waiting for data | On hold
labels: [component:..., area:..., state:...]
milestone: (optional)
parent: (optional) the number of the parent issue
priority: (optional) the GitHub issue field, only High is used so far
old-id: (optional) the register number used before 2026-11-19
closed: the date the work was finished (closed issues only)
commits: the commits that did the work
---
```

## How this maps to GitHub

| File header | GitHub | Values |
|---|---|---|
| `type` | Issue type | Feature (something to build), Bug (something broken), Task (chore, or finished work), Question (open question to research), Capture (needs captured game data), Decision (waits on the user). Task, Bug and Feature are GitHub's defaults; Question, Capture and Decision are custom types (up to 25 are allowed). A type can be changed later. |
| `labels` | Labels (per repository) | `component:` offline-server, game-client, plugin, tooling, docs, build. `area:` gacha, battles, training, quests, login, expeditions, exchange, translation, security. `state:human-work` (done by people, not the agent) |
| `status` | Project field "Status" | Backlog, Ready, Waiting on you, Waiting for data, On hold; closed issues are Done |
| `milestone` | Milestone (per repository, no due dates) | Open work: Playable offline, First public release, Translation. Finished work, in closed milestones by phase: Server foundation, First playable screens, Battles and gacha extras, Daily content and shop |
| `parent` | Sub-issue relation (up to 100 per parent) | The parent is a file number |
| `priority` | Issue field "Priority" | Urgent, High, Medium, Low; only High is set |
| `state` | Open or closed | |

The project is one user project with a board (by status), a table (by type and area) and a roadmap (by milestone); new issues are added automatically. Issue forms for a capture request and for a decision are in `.github/ISSUE_TEMPLATE/` (issue 048); they set the custom types Capture and Decision. The GitHub features are described in the [GitHub Issues documentation](https://docs.github.com/en/issues) (read 2026-11-19).

A capture issue never asks for traffic capture by itself: contacting the game's server needs the user's explicit permission (`CLAUDE.local.md`).
