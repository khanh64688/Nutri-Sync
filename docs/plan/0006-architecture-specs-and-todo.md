# Plan 0006: Architecture doc, component specs, and TODO.md replace the backlog

- **ADR:** [docs/adr/0006-architecture-specs-and-todo.md](../adr/0006-architecture-specs-and-todo.md)
- **Status:** Done
- **Date:** 2026-12-08

## Goal

`docs/architecture.md`, a complete `docs/specs/` set and a root `TODO.md` exist; the backlog
file and all references to it are gone.

## Steps

- [x] `TODO.md`: all tasks from the backlog (incl. TASK-1.5–1.7 from ADR 0005) with the same
      IDs, status, deliverables, done criteria, dependencies, and a progress table.
- [x] `docs/architecture.md`: overview, component map, scan flow, data, configuration, status.
- [x] `docs/specs/README.md` (index + status legend) and one spec per component:
      `catalogue`, `data-contract`, `configuration`, `vlm-engine`, `jev-service`,
      `scan-pipeline`, `nutrition-resolver`, `image-service`, `api`, `persistence`,
      `frontend`, `evaluation`.
- [x] Add `TODO.md` to `.gitignore` (local working file, per user request).
- [x] Delete `docs/BACKLOG_v1.md`.
- [x] Update references: `AGENTS.md` (incl. "update the spec" in the workflow), `README.md`,
      ADR 0005, plans 0002 / 0003 / 0005.
- [x] Add ADR/plan 0006 to the indexes.
- [x] Check every relative link; run `just test`.

## Files touched

- New: `TODO.md`, `docs/architecture.md`, `docs/specs/*.md`, this ADR and plan
- Deleted: `docs/BACKLOG_v1.md`
- Edited: `AGENTS.md`, `README.md`, `docs/adr/0005-…`, `docs/plan/0002-…`, `docs/plan/0003-…`,
  `docs/plan/0005-…`, `docs/adr/README.md`, `docs/plan/README.md`

## Verification

- No file mentions `BACKLOG` or "backlog" except this ADR/plan's own history.
- All relative Markdown links resolve; `just test` passes (documentation-only change).
