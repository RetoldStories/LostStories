# Repository split

This page plans the split of this repository into seven, so that the work goes quickly once it starts. It records what each repository will hold, what each tool is responsible for, how they hand data to each other, the decisions made so far and the ones still open, and a draft order of the steps. The workspace is laid out (2026-12-13); the new repositories are not built yet.

The order is: the split first, then the tooling (the data pack), then the Server, then the Manager; the battle test by testers comes after them, on the new Server (your decision, 2026-12-17, replacing the order of 2026-12-07, where the battle test came first and decided whether the Server was written). A shareable roadmap for others follows this order (published 2026-12-17, private to you until shared).

## The seven repositories

| Repository | Holds | Visibility | Language |
|---|---|---|---|
| **Legacy** (this one) | The `cgls` tool (research commands, the contributor commands and the data pipeline), the contributor package (`contrib/`), the Python prototype server as a frozen reference, and the issue history | public | Python |
| **Manager** | The command line that manages one installed server on a PC (`server/manager/` today) | public | Rust |
| **Server** | The server the game talks to, with its game rules | public | Rust |
| **Common** | The Rust code the Manager and the Server share (`server/common/` today: reading the configuration and more) | public | Rust |
| **Plugins** | The BepInEx plugins (one project per feature), today only the plugin that sends the game to our server (`plugins/CglsRedirect/` today) | public | C# |
| **Docs** | For now only the installation guide, the contribution guide and how to report a problem, published as a website with GitHub Pages; the repository is `RetoldStories.github.io`, so the website is `https://retoldstories.github.io/` | public | Markdown (mdBook) |
| **Research** | This book, the server's specification (`server/docs/` today) and the research notes, including everything learned by decompiling the game | private | Markdown |

No fifth repository for tools (your decision, 2026-12-07): `cgls` stays in Legacy and is phased out once nothing needs it any more.

Documentation is split by where its knowledge comes from (your decisions, 2026-12-17). The public Docs repository holds, for now, only how to install, how to contribute and how to report a problem; it never refers to decompiled code and never mentions DMM or the DMM player. Everything else (this book, the server's specification and the research notes, with everything learned by decompiling the game) goes into the private Research repository. Findings from the web app stay out of Docs for now and may be added later. Findings from recordings and contributors' descriptions count as public, but the recordings themselves stay in `data\`, outside every repository: they are data, not documentation. The code repositories keep only a short README (build, run, link to the documentation). The organisation's `.github` repository holds only the shared community files (contributing guide, security policy, issue and pull request templates), which GitHub uses as defaults for every repository without its own copy; no profile page (your decision, 2026-12-17).

## Folders on the maintainer's PC

Every repository is a subfolder of the project folder `G:\Code Geass\`, which is not a repository itself (your decision, 2026-12-13). The shared data is in `data\`, which is not a repository either; its layout is on [The data folder](../tooling/54-data-folder.md).

```text
G:\Code Geass\
  data\             the project's data (not a repository)
  legacy\           this repository (moved here on 2026-12-13)
  common\           Common
  manager\          Manager
  server\           Server
  plugins\          Plugins
  pages\            Docs (RetoldStories.github.io, public)
  research\         Research (private)
  github\           the organisation's .github repository (shared files only)
```

Done so far (2026-12-13, branch `data-folder`): this repository moved into `legacy\`, and its old ignored folder `local\` became `data\`, regrouped by role. The other folders are made in the split's steps. The server's settings and runtime data (`server.toml`, `server\data\`) stay in `legacy\server\` until the Manager moves, then go to `data\server\`.

## Who does what

### Legacy: `cgls` builds the game data

Building the game data is not server management, so it leaves the Manager (your decision, 2026-12-07). Only the maintainer can run it: it needs the recordings, the web cache copies and the contributions, which are private and never leave the maintainer's PC. In `cgls` the whole pipeline sits in one place:

1. **Merge** what contributors send (`cgls contrib merge`, exists).
2. **Build** the game data from the merged store, the recordings and the cache copies. These are today's `bootstrap` steps `webapp`, `web-files`, `quests`, `challenges`, `expeditions`, `battles`, `training` and `gacha`; what each does is explained in [the server's data](#the-data-pipeline-today) below.
3. **Pack** the result into a data pack (see below) and hand it out privately.

Once the servers are gone and no more contributions arrive, the data is final, and `cgls` can be phased out.

### Manager: manages one installed server

1. **The server:** start, stop, status, update.
2. **Accounts:** create, reset, delete, list, and import a saved account (what the [Save Manager](../tooling/50-tools.md#loststoriesaccounts-a-save-manager-for-our-server-analysed-2026-12-07) app does today: our `--save-account` snapshots, SMA tool backups and our own account files).
3. **Setup:** the certificate, the configuration (`server.toml`), installing and updating the data pack, and the download file list. The file list (today's `bootstrap filelist`) stays here because it is built from each player's own game folder and lists the files on that PC (proposed, 2026-12-07).

### Manager commands

Your design (2026-12-08):

```text
manager
  user
    create
      --new             a blank account with the tutorial finished
      --import <path>   a saved account
    delete
    update
    show
  server
    create        set up a server on this PC (not the plugin)
    start         in the foreground, until Ctrl+C
    stop          for later
    status        for later
  update
    [server]      the server (the default): shows the changelog, installs after y
    self          only looks for a newer manager on GitHub
    data          installs a data pack
```

- **Accounts are never overwritten.** `user create` always makes an account with a new unique id, also with `--import` (the saved account's own id is not reused). Today's `user create <id>`, which could recreate an account under its old id, goes away.
- **Choosing the account to play with is not the manager's job** (your correction, 2026-12-08): it belongs to the eventual game launcher (see [I-029](../../issues/029-plugin-start-program.md), a start program for the game with its plugins), for servers that hold several accounts. How the launcher tells the server which account to use, and what replaces today's fixed account id (`00000000-0000-4000-8000-000000000001`), is for the launcher's and the Server's design.
- **`server start`** runs the server in the foreground for now, as `serve` does today. **`server stop`** is there for later, when the manager can manage remote servers too; until then it is a stub. **`server status`** (running or not, versions, data pack) is a stub for later as well.
- **`server create`** sets up a server on this PC: `server.toml`, the certificate, the data pack and the download file list (proposed). It does **not** install the plugin into the game folder.
- **`update self`** only looks for a newer release of the manager on GitHub and says so; the user installs it by hand. **`update data`** installs a data pack the user names (it never comes from GitHub). **`update server`**, the default of `update`, shows the player the changelog of the newer server and installs it only after the player answers `y` (from the Server repository's GitHub releases, the changelog from their release notes).

Today's manager (`cargo manager`) has `serve`, `user create | delete | reset | list | show | manage`, `bootstrap` and `certs`. How they map:

| Today | In the new design | Status |
|---|---|---|
| `serve` | `server start` | decided |
| `certs` | part of `server create` | proposed |
| `bootstrap` | moves to `cgls` (decided); the download file list becomes part of `server create` and `update data` | proposed |
| (new) installing the data pack | `server create`, then `update data` | decided |
| `user create` | `user create --new` makes a blank account with the tutorial finished; `user create --import <path>` imports a saved account (our `--save-account` snapshot, an SMA tool backup or an account file) | decided |
| `user manage` (interactive editing) | `user update` | decided |
| `user list` | `user show` without an id | decided |
| `user reset` | none: `user create --new` makes a new account; the old one stays until `user delete` | decided |
| (fixed account id) | not in the manager: choosing the account goes to the eventual game launcher | decided |
| `user delete`, `user show` | unchanged | decided |

### Server

Reads its configuration, the data pack and the accounts, and answers the game. Its specification (today's `server/docs/`) lives in the private Research repository, so a change of the server's behaviour touches two repositories; a server pull request should link its documentation pull request (Research, or Docs when the guides change). Its game rules are `server/rules/`.

### Plugins

Built anew (started 2026-12-13; since 2026-12-17 it follows Docs and Research). It is built anew from the ground up, not moved: the redirect to our server and the forwarding of the game's log are written again as its first feature, in the layout of one project per feature ([Plugin development notes](../tooling/55-plugin-development.md)); today's `plugins/CglsRedirect/` serves as the reference. A translation plugin ([I-028](../../issues/028-translation-plugin.md), on hold) would join it. The plugin releases of this repository (`plugin-v0.3.0`, `plugin-v0.3.1`) are deleted once the new plugin works.

## The data pack

The data pack is the one interface between Legacy and the rest (proposed, 2026-12-07). `cgls` writes it, the Manager installs it, the server reads it. It also decouples the new server from Legacy: whatever its language, it only has to understand the pack.

- **Contents:** the web app and its game data lists, the other web files, the quest, mission and expedition definitions, the battles, the training data and the gacha data. No account data, as today's steps already guarantee.
- **Manifest:** a format version, the build date, and the path, size and SHA-256 of every file, so the Manager can check a pack before installing it.
- **Distribution:** private, through a file hoster, never GitHub, because it is the game's own content. This is how the battle data reaches testers already, by hand (see [I-034](../../issues/034-battle-data-gaps.md) and `TESTING.md`).

Open: the exact layout and the format version scheme.

## Decisions made

| Date | Decision |
|---|---|
| 2026-12-07 | Four code repositories: Legacy, Manager, Server, Plugin (Common added 2026-12-08). |
| 2026-12-07 | `cgls` stays in Legacy and is phased out later; no Tools repository. |
| 2026-12-07 | Building the game data (`bootstrap`) moves from the Manager to `cgls`; the Manager manages the server. |
| 2026-12-07 | First a general battle test by testers with the version on GitHub; the real server follows only if the battles work. (Replaced 2026-12-17: the battle test comes after the Server and the Manager.) |
| 2026-12-07 | Battle data and other game content never go to GitHub. |
| 2026-12-07 | Documentation and research text (this book, the server's specification, research notes) have one central home, not one per repository. (Changed 2026-12-17: public Docs and private Research.) |
| 2026-12-07 | That home is a Docs repository of its own, published with GitHub Pages; `.github` keeps the shared community files and a front page linking to it. (Changed 2026-12-17: Docs holds only the guides; the rest is in Research.) |
| 2026-12-07 | The Docs repository is `RetoldStories.github.io` (the organisation's site repository, website at `https://retoldstories.github.io/`). |
| 2026-12-08 | Building the game data moves to `cgls` in its Python version (the steps of `server/prototype/src/offline_server/prepare/`); the Rust port of I-058 is dropped from the Manager. |
| 2026-12-08 | The server is written in Rust. |
| 2026-12-08 | The manager's commands: `user create`, `delete`, `update`, `show`; `server create`, `start`, `stop`, `status`; `update [server]`, `update self`, `update data`. |
| 2026-12-08 | `server start` runs in the foreground for now; `server stop` and `server status` are stubs for later, when the manager may manage remote servers too. |
| 2026-12-08 | `server create` does not install the plugin. |
| 2026-12-08 | `update self` only looks for a newer manager on GitHub; the user installs it by hand. `update data` installs a data pack. |
| 2026-12-08 | The plugin repository is called Plugins: one project per feature, each an optional DLL with its own settings. |
| 2026-12-08 | `user create` has two flags: `--new` (a blank account with the tutorial finished) and `--import <path>` (a saved account); `user update` edits, `user show` without an id lists. |
| 2026-12-08 | The manager never overwrites an account: `user create` always uses a new unique id, also when importing. |
| 2026-12-08 | Choosing the active account is not a manager command; it goes into the eventual game launcher. |
| 2026-12-08 | `user create` must be given `--new` or `--import`; without a flag it does nothing (no seeded test account by default). |
| 2026-12-08 | Server updates and their changelogs come from the Server repository's GitHub releases. |
| 2026-12-08 | `update server` shows the changelog and installs only after the player answers `y`. |
| 2026-12-08 | The shared Rust code gets a repository of its own, Common, which the Manager and the Server use. |
| 2026-12-08 | Tests that need recorded game answers use small anonymised test files derived from the recordings, so the public repositories hold no account data. |
| 2026-12-08 | The new repositories start with new issues that do not refer to the old ones; the register and the old issues stay in Legacy. |
| 2026-12-13 | All repositories are subfolders of the project folder, which is not a repository; the shared data is in `data\`, not a repository either. |
| 2026-12-13 | Folder names: `legacy`, `common`, `manager`, `server`, `plugins`, `pages` (the Docs repository) and `github-profile` (the `.github` repository; renamed `github` on 2026-12-17). |
| 2026-12-13 | `data\` is regrouped by role: `sources`, `build`, `research`, `server`, `outbox`, `backup`, `downloads`, with a `README.md` of its own. |
| 2026-12-13 | `server.toml` and the server's runtime data move to `data\server\` only with the Manager. |
| 2026-12-13 | The README tells everyone to use the same layout: a project folder with the repository in `legacy\` and the data in `data\` beside it. |
| 2026-12-13 | The hatch environments are rebuilt after the move (from the lockfiles). |
| 2026-12-13 | Every new repository starts with a completely new history. No commit moves code over: each is built anew from the ground up, with the old code as a reference. |
| 2026-12-13 | Plugins is the first new repository, on GitHub as `RetoldStories/Plugins`. |
| 2026-12-13 | The plugin releases in this repository are deleted as soon as the new plugin is up and running. |
| 2026-12-13 | Plugins: CI checks only formatting and the analyzers (the game's DLLs never go to GitHub, so CI cannot build). |
| 2026-12-13 | Plugins: the redirect's settings are designed anew (no compatibility with `cgls.redirect.cfg`). |
| 2026-12-13 | Plugins: the version carries on from 0.3.1 (next 0.4.0). |
| 2026-12-13 | Plugins: logic that does not need the game gets unit tests. |
| 2026-12-13 | Plugins: moruma's storage relocator (LostStoriesStorage 0.1.0) becomes part of the repository as precompiled DLLs in `vendor\CodeGeassStorage\`, with the author's approval (given to you, 2026-12-13), and ships as an extra in our releases. |
| 2026-12-13 | Plugins: unit tests with xUnit. |
| 2026-12-17 | New order: the split, then the tooling (data pack), then the Server, then the Manager; the battle test by testers comes after them, on the new Server. |
| 2026-12-17 | The Docs repository (`pages`) is the first new repository. |
| 2026-12-17 | Docs is public and holds, for now, only the installation guide, the contribution guide and how to report a problem. It never refers to decompiled code and never mentions DMM or the DMM player. |
| 2026-12-17 | A seventh repository, Research (folder `research`), is private and holds the book, the server's specification and the research notes, with everything learned by decompiling the game. |
| 2026-12-17 | Findings from the web app stay out of Docs for now. Findings from recordings and contributors count as public; the recordings stay in `data\`, in no repository. |
| 2026-12-17 | Docs also carries a public roadmap: a short table of the phases with their status on the front page, and a roadmap page with a checklist per phase (no issue numbers, nothing private). |
| 2026-12-17 | Exception to "no mention of DMM" in Docs: the backup instructions may name the game's real folders (`LocalLow\dmm\ロススト`, `LocalLow\Unity\dmm_ロススト`), as they are about a personal backup, not about sharing data. |
| 2026-12-17 | Repositories are created when their work begins, not all at the start of the split: Server and Common with the server phase, Manager with the manager phase. |
| 2026-12-17 | `.github` holds only the shared files (contributing guide, security policy, issue and pull request templates), no profile page. |
| 2026-12-17 | The folder of the `.github` repository is `github` (was `github-profile`), as it holds no profile page. |
| 2026-12-17 | The public roadmap has seven phases: 1 redirect plugin, 2 tools for the game data, 3 server, 4 manager, 5 testing with players, 6 first public release, 7 translation plugin (last). The split has no phase of its own there; Research is not on the public roadmap. |
| 2026-12-17 | Licences: the Docs website's text is CC BY 4.0 (`LICENSE`); code in it (examples, commands, configuration) and all code repositories are MIT (`LICENSE-CODE` in Docs, `LICENSE` in the code repositories). |

## Open decisions

None at the moment; the data pack's layout and version scheme are open (see above). The history was settled on 2026-12-13: every new repository starts fresh.

## Draft order

Every new repository is built anew with a new history (2026-12-13); the old code is the reference, not the source of a move. A repository is created when its work begins, not in advance (2026-12-17). Order of 2026-12-17:

1. **Workspace** (done 2026-12-13): this repository in `legacy\`, the data in `data\`.
2. **Split:**
    1. **Docs** (first; done 2026-12-17, live at `https://retoldstories.github.io/`): create `RetoldStories.github.io` (folder `pages`) with the installation guide, the contribution guide and how to report a problem, publish it with GitHub Pages.
    2. **Research:** create the private repository (folder `research`) with the book, the server's specification and the research notes.
    3. **`.github`** (folder `github`; done 2026-12-17): the shared files only, no profile page.
3. **Redirect plugin** (public roadmap phase 1): commit and publish the Plugins repository with the rebuilt redirect plugin (and the translation scaffold and the storage relocator), test it in the game, first release 0.4.0; then delete the old plugin releases here.
4. **Tooling (Legacy)** (phase 2): move the data building into `cgls`, define the data pack, and add `cgls` commands to build and pack it.
5. **Server** (phase 3): create the Server and Common repositories, then Common and the Rust Server with the rules, written against the data pack and the specification, with anonymised test files.
6. **Manager** (phase 4): create the Manager repository; without `bootstrap` except the file list, with the data pack install, the account and server commands, and the restricted certificate authority (I-032).
7. **Battle test** (phase 5) by testers on the new Server, and the in-game tests of everything not tried yet (I-030).
8. **Legacy:** remove what was rebuilt elsewhere, point the README to the new repositories, and mark the prototype as frozen.
9. **First public release** (phase 6): the plugin install for ordinary PCs (I-064), the installation guide tried on an everyday PC (I-065), the start program (I-029).
10. **Translation plugin** (phase 7, last): the translation plugin in the Plugins repository (I-028); on hold until then.

After that, not as phases: new accounts and the tutorial, the guild, the arena and multi-front battles, chat, times outside Japan.

## The data pipeline today

For reference, `cargo manager bootstrap` (2026-12-07, read from the code) runs nine steps in this order, reading `[prepare]` and writing `[content]` of `server.toml`. A step whose setting is missing is skipped; a step that fails stops the run.

| Step | Reads | Writes |
|---|---|---|
| `webapp` | cache copies, contributed list entries | the web app and the game data lists (newest version wins, lists with account data dropped) |
| `web-files` | cache copies | every other web file, never API answers |
| `quests` | cache copies, recordings, contributed quests | quest and chapter definitions, without progress |
| `challenges` | cache copies, recordings | mission definitions |
| `expeditions` | cache copies, recordings | expedition area definitions |
| `battles` | recordings | battle data per quest, drops removed |
| `training` | recordings, the web app's `CardUtil.js` | training rooms, experience and growth tables |
| `gacha` | recorded rate popups | pools, rates and bonus KMFs per banner |
| `filelist` | the game's `raw_data` (read-only) | the download file list of this PC |

[The commands page](../introduction/01-commands.md) still says some steps need a Python command afterwards; all are ported to Rust (the Python originals are kept as the reference of the tests). To be corrected.
