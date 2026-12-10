# Plan 0001: Record every change with an ADR, then a plan

- **ADR:** [docs/adr/0001-record-changes-with-adr-and-plan.md](../adr/0001-record-changes-with-adr-and-plan.md)
- **Status:** Done
- **Date:** 2026-12-08

## Goal

Make "ADR first, then plan, then implement" the documented workflow for every change, with
templates so each new record is quick to write.

## Steps

- [x] Write ADR 0001 (`docs/adr/0001-record-changes-with-adr-and-plan.md`).
- [x] Write this plan (`docs/plan/0001-record-changes-with-adr-and-plan.md`).
- [x] Add `docs/adr/README.md`: numbering/naming rules, status values, template, index.
- [x] Add `docs/plan/README.md`: naming rules, template, index.
- [x] Add a "Change workflow: ADR → plan → implement" section to `AGENTS.md` (and the new
      folders to its layout section).
- [x] Link the ADR and plan folders from `README.md`.

## Files touched

- New: `docs/adr/README.md`, `docs/adr/0001-record-changes-with-adr-and-plan.md`,
  `docs/plan/README.md`, `docs/plan/0001-record-changes-with-adr-and-plan.md`
- Edited: `AGENTS.md`, `README.md`

## Verification

- Documentation-only change: no code or tests affected. `just test` still passes.
- `CLAUDE.md` imports `AGENTS.md`, so Claude Code picks the rule up automatically.

## Follow-ups

- [x] Backfilled ADRs for earlier decisions (2026-12-08): 0002 GPT-6 Luna primary, 0003
  per-slot VLM configuration, 0004 uv + just + AGENTS.md, 0005 Jev-first pipeline (Proposed).
