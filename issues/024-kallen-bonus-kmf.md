---
title: Add a bonus KMF for Kallen on test banner 9001
type: Feature
state: closed
labels: [area:gacha, component:offline-server]
milestone: Battles and gacha extras
old-id: I-5
closed: 2026-11-18
commits: [804841e]
---

The test banner's limited pilot, Kallen ナイトオブイレヴン (card 103048),
brings her ボールス (Bors, KMF 2820) like the real bonus KMFs: a new KMF on
the first pull, +1 core luminous after that, also when taken from the
exchange. Set in `bonus_kmfs` in `rules/gacha.toml`, which gives a bonus
KMF to any pilot without a captured one. Not tested in the game yet.
