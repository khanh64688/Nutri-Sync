# ADR 0017: Escape the report cover class code

- **Status:** Proposed
- **Date:** 2026-12-14
- **Plan:** [Plan 0017](../plan/0017-escape-report-cover-class-code.md)

## Context

The populated course report fails to compile because the class code contains a literal underscore in a LaTeX text field.

## Decision

Escape the underscore in the cover field and document how to enter literal underscores in cover text.

## Alternatives considered

A separate copy would leave the main report source unable to compile. Changing how every cover field is parsed would add more machinery for a one-character syntax fix.

## Consequences

The rendered class code retains the underscore. Future edits to LaTeX fields follow standard text escaping.
