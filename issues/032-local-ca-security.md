---
title: Make the local CA safe for players' PCs
type: Feature
state: open
status: Ready
labels: [area:security, component:offline-server, component:plugin]
milestone: First public release
priority: High
old-id: I-32
---

High priority: must be solved before the first public release.

The game trusts our server through our own CA in the Windows certificate
store. On a player's PC that CA would be trusted for every website, so
whoever has its key could fake any site for that PC. Limit or replace it:
a CA restricted to our names, a CA per installation whose key is deleted
after signing, or pinning our server certificate in the BepInEx plugin
instead of trusting a CA system-wide. Also provide a way to remove the CA
again. Details: server/docs/30-replacing-the-server.md.

Since 2026-11-22 the BepInEx plugin is the only redirect, so pinning our
certificate in the plugin is the natural fit.

Decided 2026-12-03: `cargo manager certs` keeps calling `openssl` from Git for Windows (players who want to contribute have Git anyway), so the `rcgen` crate is not added. Checked 2026-12-03 for the record: `rcgen` 0.14.10 can restrict a CA to names (a critical name constraints extension), but with its default `ring` backend it cannot make RSA keys, only ECDSA; RSA needs the `aws-lc-rs` backend with a heavier build. Not verified: whether the game accepts an ECDSA certificate, and whether Windows enforces the constraint for the game's TLS stack. A CA restricted to our names can still be made with `openssl` (`nameConstraints=critical,permitted;DNS:...`); not tried.
