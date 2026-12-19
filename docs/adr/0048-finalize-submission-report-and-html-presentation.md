# ADR 0048: Finalize the submission report and HTML presentation

- **Status:** Accepted
- **Date:** 2026-12-19
- **Plan:** [Plan 0048](../plan/0048-finalize-submission-report-and-html-presentation.md)

## Context

The Phase 4 report and metrics have been completed. The user requested a last review of the
course report for submission and a presentation explaining the architecture, benchmark
results, latency and cost.

## Decision

Review all report sections against the implemented specs and stored benchmark records. Correct
submission metadata, final-status wording, references, and explain the cost breakdown from
the recorded attempts. Deliver a locally runnable, self-contained Vietnamese HTML slide deck
using the report's verified results and attributed benchmark imagery. Include accessible
navigation, fullscreen support, speaker notes, and a printable 16:9 layout.

## Alternatives considered

A cloud-hosted slide deck would require an online service. A separate slide asset directory
would make sharing a single HTML file less reliable. A self-contained deck with embedded
local visuals satisfies the requested format and can run without network access.

## Consequences

The report and presentation use the same saved observations and keep the study limitations
visible. No model, data contract, evaluation threshold or benchmark input changes.
