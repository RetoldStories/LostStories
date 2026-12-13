# Plugin development notes

This page collects what to keep in mind when we develop our BepInEx plugins further, in particular for the Plugins repository of the [repository split](../project/96-repository-split.md) (its name and the layout of one project per feature are decided, 2026-12-08). It compares our redirect plugin with the storage relocator of another group and proposes one layout for all our features. How BepInEx, Harmony and our redirect plugin work is explained on [BepInEx and our plugins](53-bepinex.md); the other group's tools are described on [Tools](50-tools.md#loststoriesstorage-a-storage-relocator-plugin-analysed-2026-12-08).

## Two ways to change the game

A BepInEx feature can change the game at two moments:

- **At runtime, as a plugin** (`BepInEx\plugins\`). The chainloader loads it once Unity runs, and it changes methods with Harmony from then on. This is enough when the game asks for the value after the plugins have loaded, or when the plugin can make the game ask again.
- **Before the game's code loads, as a preloader patcher** (`BepInEx\patchers\`). It rewrites the game's DLLs in memory (with Mono.Cecil) before they load; the files on disk stay unchanged. This is needed when the game or Unity uses a value before any plugin runs.

Our redirect is a plain plugin, and that is enough (verified in the test VM, 2026-11-14): it hooks `Zero.Config.Environment.GetServerConnectionData` with a Harmony postfix, and every host the game uses (web app, API, catalogs, bundles) comes from there; because the game may have set its connection data before the plugin loaded, the plugin sets the connection type once more when it starts. The storage relocator needs both parts, because `Application.persistentDataPath` and the raw data path are read before the plugins load (verified from its code, 2026-12-08).

## The two plugins compared

| | LostStoriesStorage (other group, 0.1.0) | CglsRedirect (ours, 0.3.1) |
|---|---|---|
| Plugin | `BepInEx\plugins\CodeGeassStorage\CodeGeassStorage.dll` | `BepInEx\plugins\CglsRedirect.dll` |
| Preloader patcher | `BepInEx\patchers\CodeGeassStorage.Boot.dll` | not needed |
| Settings | its own `.ini` in `BepInEx\config\`, read by its own parser so that the patcher and the plugin share one file | BepInEx's config system, `BepInEx\config\cgls.redirect.cfg` |
| How it patches | rewrites `Assembly-CSharp` and `Unity.Addressables` in memory, plus Harmony | Harmony only, at runtime |
| On an error | closes the game | logs it |
| Complete core libraries | expects them in `<game folder>\unstripped_corlib` | `BepInEx\corlib`, set in `doorstop_config.ini` |

## Proposed layout: one project per feature

One repository ("Plugins"), one project per feature, each an optional DLL with its own settings, released together as one set. Players install only what they need, and a broken feature cannot take the others down (for example, a translation fault must never stop the game from reaching our server).

1. **Plugin:** `BepInEx\plugins\<Feature>\<Feature>.dll`, in a folder of its own (BepInEx searches subfolders), so that its files stay together and are easy to remove. The redirect moves from `BepInEx\plugins\CglsRedirect.dll` to `BepInEx\plugins\CglsRedirect\CglsRedirect.dll`.
2. **Settings:** `BepInEx\config\cgls.<feature>.cfg` through BepInEx's config system, as the redirect does now. A feature with a patcher needs settings before that system is available to plugins; it then reads the same `.cfg` file itself (the relocator wrote its own small parser for this).
3. **Patcher, only when needed:** `BepInEx\patchers\<Feature>.Boot.dll`, for a feature that has to act before the game's code loads. The plugin should check that its patcher ran (the relocator passes the paths through an environment variable and refuses to start otherwise), so that half an install fails clearly instead of half working.
4. **Names:** plugin GUIDs `cgls.<feature>`, as `cgls.redirect` today.
5. **Failure:** decide per feature whether an error closes the game (right for storage: playing on the wrong data folder could damage the copy) or only logs (right for the redirect's log forwarding).

Candidate features: the redirect with the chat redirect ([I-025](../../issues/025-chat-redirect.md)) added to it; storage relocation, if we build our own or adopt the idea; translation ([I-028](../../issues/028-translation-plugin.md), on hold).

## Open

- **One place for the complete core libraries.** Ours and the other group's tools expect them in different folders. For the player install ([I-064](../../issues/064-package-the-plugin-install.md)) we need one convention, ideally the one the other groups already use (`unstripped_corlib` in the game folder, which the SMA tool installs), if it works with our Doorstop settings. Untested.
- **Running next to other groups' plugins.** The redirect and the storage relocator patch different parts of the game and neither declares the other incompatible, so they should run together. Untested. The relocator refuses to run with the other group's combined "CodeGeassOffline" plugin, which we do not have.
- **Moving the redirect into its own folder** changes the install instructions (README step 7, `cgls server vm bepinex`). To do together with the repository split.
