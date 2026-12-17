# ADR 0031: Implement the meal scan API

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0031](../plan/0031-implement-meal-scan-api.md)

## Context

TASK-2.3 exposes image preparation, recognition, and catalogue nutrition as FastAPI endpoints.
Database persistence is scheduled for TASK-2.4, while the reject flow already needs to reuse a
prepared image and confirmation needs to close the session.

## Decision

Expose scan, reject, and confirm under `/api/v1/meals`. Store the prepared JPEG and latest outcome
in a process-local scan session with a 15-minute default expiry. Serialize reject and confirm per
session and release the image on confirmation. Keep confirmed meal records in process memory for
TASK-2.3. Resolve nutrition from the server catalogue using the submitted portion and toppings.
Allow a calorie override for a name-only dish from the scan, with macros absent.

Use FastAPI with Uvicorn and `python-multipart`, and test requests offline with HTTPX and fake
providers. Return Vietnamese error messages through a typed error envelope.

## Alternatives considered

Returning the JPEG to the frontend for every rejection would require a new upload. Adding the
database now would combine the HTTP API and persistence tasks.

## Consequences

The API supports a complete scan-to-confirm flow in one server process. In-memory records expire
or are lost on restart. TASK-2.4 can replace this storage with durable repositories.
