# ADR 0006: Architecture doc, component specs, and TODO.md replace the backlog

- **Status:** Accepted
- **Date:** 2026-12-08
- **Plan:** [docs/plan/0006-architecture-specs-and-todo.md](../plan/0006-architecture-specs-and-todo.md)

## Context

The project's engineering knowledge was spread across the PRD (Vietnamese, product-level), a
long Vietnamese task backlog (`docs/BACKLOG_v1.md`) and ADRs. There was no single description
of how the system fits together, and no per-component description of behaviour, inputs and
outputs — the backlog mixed *what to build* with *how it works*. After ADR 0005 changed the
architecture, the backlog had to be patched in many places, which shows how fragile that mix is.

## Decision

- **`docs/architecture.md`** — one overview of the whole system: components, request flow,
  data, configuration, and links to ADRs and specs.
- **`docs/specs/`** — one spec per component describing behaviour, inputs/outputs, rules and
  tests, each marked **Implemented**, **Partially implemented** or **Planned**. Specs are the
  source of truth for *how* a component works.
- **`TODO.md`** (repo root) replaces `docs/BACKLOG_v1.md` as the task list: same task IDs
  (`TASK-0.1` … `TASK-4.3`) so existing references stay valid, with status, deliverables,
  done criteria and dependencies. `docs/BACKLOG_v1.md` is deleted and every mention of it or of
  "the backlog" is updated to `TODO.md`.
- **`TODO.md` is git-ignored** (local working file): the user edits it constantly and does not
  want those edits in history. Task IDs, specs, ADRs and the PRD remain the committed record.
- **Language:** architecture, specs and TODO are written in English (like the ADRs and code).
  The PRD stays in Vietnamese; user-facing UI text quoted in specs stays in Vietnamese.
- **Roles:** PRD = what and why (product); ADR = decisions; plan = steps for one change;
  architecture + specs = how the system works; TODO = what is left to do.

## Alternatives considered

- **Keep the backlog and add specs:** two places describing work, the problem this fixes.
- **Specs inside the PRD:** the PRD is a product document for the committee, in Vietnamese;
  component detail would bloat it.
- **Translate the backlog in place:** keeps the misleading mix of tasks and design.

## Consequences

- Because `TODO.md` is not committed, fresh clones (other contributors, cloud agents, CI) have
  no task list, links to it from committed docs only resolve locally, and it has no backup in
  git. Committed docs must not depend on its contents; specs state each component's status.
- Behaviour changes must update the relevant spec (added to the ADR → plan workflow in
  `AGENTS.md`).
- Earlier ADRs/plans referred to `docs/BACKLOG_v1.md`; those path references are updated to
  `TODO.md` (a file-reference fix, not a change to the decisions).
- Writing the specs surfaced a data fact: every `true_calories` / macro value in
  `ground_truth.json` equals the catalogue formula exactly, so benchmark calorie error measures
  recognition mistakes only, not catalogue accuracy (recorded in `docs/specs/evaluation.md`).
