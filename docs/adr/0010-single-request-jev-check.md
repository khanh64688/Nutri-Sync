# ADR 0010 — Single-request Jev check

- **Status:** Proposed
- **Date:** 2026-12-10
- **Plan:** [Plan 0010](../plan/0010-single-request-jev-check.md)

## Context

Checking whether the configured Jev model can answer a real request needs only one photo. The comparison benchmark can run a second Jev inference and call the VLM for the same photo.

## Decision

Add `just check-jev` to submit the first `tune` photo with the existing food, image quality and dish questions. Use the configured Jev model, disable retries through `JevClient`, confirm before the billed request and print the parsed prediction and elapsed time. The dry run prepares the photo locally.

## Alternatives considered

A model-list request verifies account access. A single inference also verifies image input and response parsing.

## Consequences

The check makes at most one request and can be run independently of the comparison benchmark. One image measures availability at the time of the check.
