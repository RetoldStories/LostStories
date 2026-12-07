# Contributing

Thank you for helping. This project builds an unofficial offline server for Code Geass: Lost Stories (ロススト). Read the [README](README.md) first to see what it is and what works today.

You can help without writing code. Pick what fits you.

## Ways to help

| You | What to do |
|---|---|
| **Play the game on PC** | Share game data we do not have yet, or record what the game and its server say during a battle or a menu action. Start with [Sharing game data](docs/introduction/61-sharing-game-data.md) and [Recording the game](docs/introduction/60-capturing-for-contributors.md). The contributor program removes your account data before packing. How to hand the packed file over is not decided yet ([issue 035](issues/035-contributor-delivery.md)): open an issue first, and do not attach the file or any raw recording to a public issue. |
| **Test** | Follow the README and the checklists in [TESTING.md](TESTING.md), then tell us where it went wrong or where a screen behaves differently from the real game. |
| **Write** | Fix or improve the documentation in `docs/` and `server/docs/`. |
| **Code** | Work on the server, the Rust manager, the tools or the plugins, see below. |

## Rules that always apply

- **No game files, no private data.** Never add game files (bundles, images, audio, video, decompiled game code), raw traffic recordings, web-cache copies, account data or tokens to the repository, in an issue or in a pull request. `local/` is ignored by Git for this reason.
- **No personal paths or settings.** Your own settings live in files Git ignores, such as `server/server.toml` (copy of `server/server.example.toml`). Do not commit them. Use `<user>` or relative paths in documentation.
- **Do not contact the official game server** from code, scripts or tests, and do not add anything that does. Our server and our tools only read local files. Recording real traffic is only for contributors who choose to, on their own account, as the guide describes.
- **Never delete or change original game files.** Everything works on copies.
- **Ask before adding a dependency** (Python package, Rust crate, NuGet package): open an issue or say so in the pull request, with the name, the reason and its source. Third-party programs are never downloaded by the project's commands without the user knowing.

## Setting up for code

Follow the README steps 1 and 2, then copy `server/server.example.toml` to `server/server.toml`. You need Git, Rust (with the nightly toolchain for formatting), Python 3.12, uv, hatch and, for the documentation book, [mdBook](https://rust-lang.github.io/mdBook/). Create the server's Python environment once with `hatch env create server`. The [Project layout](docs/introduction/02-project-layout.md) shows what is where. All commands run from the repository root.

| What | Command |
|---|---|
| Server tests | `hatch run server:test` |
| Server type check | `hatch run server:types` |
| Python lint and format | `hatch check code --fix`, `hatch check fmt --fix` |
| Rust build and tests | `cargo build`, `cargo test` |
| Rust lint | `cargo clippy` |
| Rust format | `cargo +nightly fmt` (the settings in `rustfmt.toml` need nightly) |
| Documentation book | `mdbook build` (output in `local/book/`) |

The full command list is in [Commands](docs/introduction/01-commands.md).

## Code style

- **Python:** ruff with the settings in `server/prototype/ruff.toml` and `ruff.toml` (two-space indents, 80 columns), strict type checking with basedpyright.
- **Rust:** edition 2024, `rustfmt.toml` and `clippy.toml` in the root.
- **Names say what a value is.** Comment the *why*, not the *how*, and give every function a doc comment.
- **Keep changes small.** A fix is as slim as it can be. Do not create a function only to test it, and do not add a test that only restates the code. A test should cover behavior that could really break.
- **Tests:** run them before you open a pull request. A change in how the server answers needs a test or an updated page in `server/docs/`.

## Documentation

- The documentation is an mdBook in `docs/`. A new page goes into `docs/SUMMARY.md` and into the table in `docs/README.md`. Run `mdbook build` to check it.
- The server's specification lives in `server/docs/` (what the game expects and how our server answers: wire formats and behavior, not Python). List a new page in `server/docs/README.md`.
- Write for the reader: pages start with a short paragraph that says what they cover. Put the conclusion first. Prefer short sentences, and use a table only for data that is really tabular.
- **Mark claims as verified or not**, and give dates as `YYYY-MM-DD`. Fix outdated statements instead of adding contradicting ones.
- Pages for AI agents are in `docs/agents/`: short facts, paths and commands.

## Issues

Every issue is a file in [`issues/`](issues/README.md) with a permanent ID `I-NNN` (the file number) and an entry in the register `docs/project/92-issues.md`. To propose work, open a GitHub issue; the forms for a capture request (type Capture) and for a decision (type Decision) are there for those cases. A maintainer turns it into an issue file when it is accepted. If you open a pull request that finishes an issue, name it in the description.

## Commits and pull requests

1. Branch from `main`. Use a descriptive branch name.
2. **One commit per topic.** If the subject needs "and", split the commit.
3. Use [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): Description`. Types: `feat`, `fix`, `docs`, `refactor`, `test`, `build`, `ci`, `style`, `perf`, `chore`. Scopes already in use are in `git log`, for example `docs(battles): Record how battles are played`. Mark a breaking change with `!` before the colon.
4. The subject line is at most 50 characters, starts with a capital letter after the colon, is in the imperative mood ("Add", not "Added") and has no final period.
5. Add a body only when the reader needs context the diff cannot give: why the change was needed, what you rejected, side effects. Separate it from the subject with a blank line and wrap it at 72 characters.
6. The version of the server and of `cgls` follows [Semantic Versioning](https://semver.org/). While the major version is 0, breaking changes are fine, but point them out.
7. In the pull request, say what changed and why, how you tested it, and what you could not test. Our server is rarely tested in the game itself, so please say so when you did not.

## License

By contributing you agree that your work is published under the [MIT license](LICENSE) of this project.
