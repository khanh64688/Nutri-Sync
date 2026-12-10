# ADR 0001: Record every change with an ADR, then a plan, before implementing

- **Status:** Accepted
- **Date:** 2026-12-08
- **Plan:** [docs/plan/0001-record-changes-with-adr-and-plan.md](../plan/0001-record-changes-with-adr-and-plan.md)

## Context

NutriSync is a research project whose design has already shifted several times without a
written trail: the primary VLM moved from Gemini to GPT-6 Luna, model/timeout settings were
split into primary/fallback slots, uv + just were adopted, and a Jev-first pipeline is under
evaluation. The reasoning behind each choice lives only in chat history, which is lost between
sessions and invisible to other contributors, AI agents, and the thesis committee.

The final report (TASK-4.3) also needs to justify design decisions with evidence.

## Decision

Every change to the project follows this order:

1. **ADR first** — write `docs/adr/NNNN-<slug>.md` describing the context, the decision, the
   alternatives considered, and the consequences.
2. **Plan second** — write `docs/plan/NNNN-<slug>.md` (same number and slug as the ADR) listing
   the concrete steps, files touched, tests, and how the change will be verified.
3. **Then implement**, ticking plan steps as they are completed.

The rule is written into `AGENTS.md` so every AI agent (and human) follows it. Templates and
indexes live in `docs/adr/README.md` and `docs/plan/README.md`.

## Alternatives considered

- **No written records (status quo):** fastest, but decisions get lost and are re-argued.
- **ADRs only, no plans:** captures *why* but not *how*; agents still improvise steps.
- **ADRs only for "big" changes:** less overhead, but "big" is subjective and was rejected in
  favour of a simple rule that applies to every change.

## Consequences

- Positive: a searchable history of why the system looks the way it does; material for the
  research report; agents start each change from an agreed plan.
- Negative: overhead for small changes. Mitigation: ADRs and plans for small changes may be a
  few lines long.
- Decisions made before this ADR were backfilled as ADRs 0002–0005.
