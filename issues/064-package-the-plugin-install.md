---
title: Package the plugin install for players' PCs
type: Task
state: open
status: Backlog
labels: [component:plugin, component:tooling, area:security]
milestone: First public release
---

Players cannot finish the install on their own PC yet: BepInEx only starts with complete .NET core libraries, and we have no way to give them out.

The game ships stripped `mscorlib.dll`, `System.dll` and `System.Core.dll`, and BepInEx and Harmony call functions that were removed ([BepInEx and our plugins](../docs/tooling/53-bepinex.md#the-games-stripped-core-libraries)). In the test VM we use complete copies of Unity 2021.3.5, taken from another Unity program on the maintainer's PC. They are Unity's build output and must not be passed on. The README (step 7) says so and points here.

To decide: where players get complete libraries legally (for example from a Unity 2021.3 Editor install, not yet checked which folder holds them), or whether the plugin can avoid them. Also open: a command that installs BepInEx and the plugin into a player's game folder the way `cgls server vm bepinex` does for the VM, a built plugin as a download so that players need no .NET SDK, and the removal again. The certificate risk of issue 032 stays.
