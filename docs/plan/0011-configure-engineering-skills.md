# Plan 0011 — Configure Matt Pocock’s engineering skills

- **ADR:** [ADR 0011](../adr/0011-configure-engineering-skills.md)
- **Status:** In progress
- **Date:** 2026-12-12

## Goal

Give the engineering skills a repository-specific issue tracker, triage vocabulary, and domain documentation layout.

## Steps

- [x] Confirm the tracker, label vocabulary, and documentation draft with the user.
- [x] Write the configuration and link it from `AGENTS.md`.
- [ ] Verify the GitHub repository and create any missing triage labels.
- [x] Verify documentation links and run `just test`.

## Files touched

`AGENTS.md`, `docs/agents/`, and the ADR and plan indexes.

## Verification

The configuration links resolve. `just test -q --tb=short` passed 95 offline tests. GitHub label verification is pending.
