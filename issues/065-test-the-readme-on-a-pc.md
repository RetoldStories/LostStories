---
title: Test the README on an everyday PC
type: Task
state: open
status: Backlog
labels: [component:docs]
milestone: First public release
---

The README has only been followed on the test computer. Someone has to follow it from the top on an ordinary Windows PC and report where it went wrong.

The steps cover installing the programs, copying the game's web cache, preparing the server's data, making and trusting the certificate, installing the plugin, and playing. Things to watch: the Python steps of `bootstrap`, the game folder paths on a PC where DMM Game Player put the game somewhere else, and the core libraries of issue 064. Each wrong or missing step becomes a fix in the README or an issue of its own. Also check that step 9 removes everything again.
