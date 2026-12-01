---
title: Let the player build their account in an interactive setup
type: Feature
state: open
status: Backlog
labels: [component:offline-server]
parent: 058
---

When the server starts for the first time, ask the player how their account should look: a fresh one that starts at the tutorial, or an existing one they rebuild by hand (currencies, items, pilots, KMFs, levels, story progress). The answers are written to a profile file, so the same account can be made again without questions.

This is a sketch, not built (2026-11-19). The fresh account needs the tutorial (issue 022). The interactive part is meant for the Rust command line (issue 058, `clap` and `inquire`); the Python prototype does not need it.

## Flow

1. Fresh or existing. A later third choice: import the account from the player's own game cache, read locally and never sent anywhere (not checked yet how complete that data is).
2. Basics: name, rank, emblem.
3. Currencies and items: free and paid Sakuradite and gold as numbers, then a loop to add more items with type-to-filter.
4. Story progress: part, then chapter, then quest ("cleared up to here"), and one question whether all missions of the cleared quests are done.
5. Pilots, nested: pick a character (filter by name), then one of her units (title and rarity), then its level; repeat. KMFs the same way, and a pilot's bonus KMF is offered when the pilot is added (our server already knows these pairs).
6. A summary of everything chosen, a confirmation, and `profile.toml` is written. `--profile file` skips every question.

Every list prompt gets bulk actions ("all units of this character", "everything of rarity ★N or better", "same level for all"), and Esc goes back one step. The names come from the master lists the server already has. The profile extends today's fixed-user rules (`FixedUserRules`).

## Prompt library: `inquire` or `cliclack`

Suggestion: **`inquire`**. All of this is from memory and has to be checked on crates.io before deciding.

- The nested flow needs back navigation. `inquire` reports "cancelled" (Esc) as its own error, so each step can pop to the previous one. `cliclack` reports it as an I/O error to inspect.
- Long lists need filtering. In `inquire` typing filters a `Select` by default, and `MultiSelect` and autocomplete exist. `cliclack` has fewer prompt kinds.
- `cliclack` has a nicer guided look (intro and outro frames, log lines, a spinner, progress bars), which would suit a short first-run flow better than a long form. It is the better pick if the questions stay few.
- Both work only on a terminal. Check `std::io::IsTerminal` first, and take the saved choice or flags when there is none.

## Open for later

- Which per-unit fields the client needs besides the level (limit break, skills, bond level), and the defaults.
- Whether the setup lives in `serve` or in a separate `new-account` command that `serve` offers.
- The exact profile format. `profile.toml` has two readers, the wizard (writer) and `user create` in `server/common/` (reader), so it should be one typed struct there; also whether it replaces `rules/fixed-user.toml` or becomes one case of it.
- The final choice of the prompt library.
