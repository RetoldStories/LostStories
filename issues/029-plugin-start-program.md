---
title: Build a start program for the game with its plugins
type: Feature
state: open
status: Ready
labels: [component:plugin, area:translation, component:game-client]
milestone: First public release
parent: 028
old-id: I-19
---

Check that the game starts with BepInEx and our
plugins, and that a game update does not remove them. So far they
run only in the VM copy.

Decided 2026-12-05: we need our own start program, because an automatic update of the game (the developer's
last update, expected 2026-12-06, would otherwise replace the install
folder of everyone who uses the offline server). The start program starts the
game with BepInEx and our plugins.

Open (nothing designed or tried yet): how the start program starts the game and what the game needs for that (its start parameters);
how it is packaged for players (see I-064). The original question, that
the plugins run at all, is replaced by this.
