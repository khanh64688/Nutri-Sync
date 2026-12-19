# ADR 0011 — Configure Matt Pocock’s engineering skills

- **Status:** Accepted
- **Date:** 2026-12-12
- **Plan:** [Plan 0011](../plan/0011-configure-engineering-skills.md)

## Context

The engineering skills need a shared issue tracker, triage vocabulary, and a way to find domain documentation. ADR 0004 puts shared agent guidance in `AGENTS.md`. ADR 0006 defines the role of component specs and the local phase checklist.

## Decision

Use GitHub Issues in `khanh64688/Nutri-Sync` for tickets and proposals published by the skills. Use the five default triage labels and keep pull requests out of the triage queue. Document one domain context with root `GLOSSARY.md`, existing `docs/adr/`, and relevant component specs. Link the three configuration files from `AGENTS.md`.

## Alternatives considered

Local Markdown would put the skills’ tickets in `.scratch/` and make shared triage depend on exchanging files. A glossary per component would split the vocabulary used across the same food recognition and nutrition workflow.

## Consequences

GitHub operations require an authenticated `gh` session with access to the repo. Component behavior is specified in `docs/specs/`, and phase progress is tracked in the existing local checklist. The root glossary is created when the first term is settled.
