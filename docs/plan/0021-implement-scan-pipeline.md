# Plan 0021: Implement scan orchestration

- **ADR:** [ADR 0021](../adr/0021-implement-scan-pipeline.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Complete TASK-1.7 with typed outcomes, safe fallback and reject behaviour, and offline route coverage.

## Steps

- [x] Specify routing outcomes and stage telemetry.
- [x] Implement the shared data contract and scan pipeline.
- [x] Test routing, normalization, rejection, and telemetry offline.
- [x] Update the architecture, task status, and indexes.

## Files touched

Scan, Jev, data-contract and architecture docs, recognition schemas and services, offline tests, and the local task list.

## Verification

All 142 offline tests passed, including scan routing with fake recognizers.
