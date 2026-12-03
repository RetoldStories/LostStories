# Security

This project runs a local server for the game and asks you to trust a local certificate authority on your PC while you use it (see the [README](README.md#read-this-first) and [issue 32](issues/032-local-ca-security.md)). Security problems in that setup are the most important ones to report.

## Reporting a problem

Please **do not open a public issue** for a security problem. Use GitHub's private reporting instead: open the **Security** tab of this repository and choose **Report a vulnerability**. Say what you found, how to reproduce it, and which version (a commit or a release tag).

We will answer as soon as we can. This is a small hobby project run by volunteers, so please be patient.

## What counts

- The certificate: how it is made, what it is trusted for, how its key is kept or removed.
- The plugin and the install steps: anything that changes your PC more than the README says.
- The server: anything that lets another computer on your network read or change your data. The server should listen only on your own PC (`host = "127.0.0.1"`).
- Anything in the repository that exposes private data (account data, tokens, recordings).

Problems in the game itself or in the official servers are not ours to fix; please report those to their owners.

## Supported versions

The project is at version 0.x and unreleased. Only the latest `main` and the latest release are looked at.
