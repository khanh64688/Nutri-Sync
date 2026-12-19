# ADR 0044: Implement meal review and confirmation

- **Status:** Proposed
- **Date:** 2026-12-19
- **Plan:** [Plan 0044](../plan/0044-implement-meal-review-and-confirmation.md)

## Context

TASK-3.3 needs the user to correct the recognized dish, adjust its portion and toppings,
and save it. The scan response contains an estimate and the current dish's toppings, but its
rounded totals cannot reconstruct the exact base nutrition, and Jev alternatives carry only
names and scores. The catalogue is the source of nutrition values.

## Decision

Extend `ScanResponse` with typed `review_options` containing the catalogue base calories and
macros, portion coefficients, tolerance, dish type and toppings for the recognized dish and its
known alternatives. Populate these from the backend's loaded catalogue on scan and reject.
Keep the current response fields for existing consumers.

The client starts with the recognized portion and toppings. Selecting a Jev alternative starts
its review at the standard portion with no extra toppings, since Jev did not estimate those for
the alternative. Recalculate the calorie range and macros locally with the resolver formula.
When no suggestion fits, explicitly reject the displayed dish using the existing scan ID,
then review the returned VLM result. The retake screen offers the existing prepared file for an
explicit `use_photo_anyway` scan or lets the user capture another photo.

Submit the user's selected dish, portion and topping IDs to the existing confirm endpoint.
The server resolves nutrition and stores the meal as before. Show a saved state using the
confirmed response. For unsupported dishes, display the name and unsupported message and let the
user enter their own calorie value if they wish to save. Handle errors, concurrent submissions,
and already-confirmed or expired scans without silently retrying recognition.

## Alternatives considered

- Fetch the catalogue on each review. Including the few relevant dish records in the scan
  response avoids an extra request and exposes only the data needed for this interaction.
- Reconstruct the base portion from rounded scan totals. The resulting values can differ from
  the catalogue, and alternative dishes have no totals at all.
- Ask Jev again for each alternative or edit. The user can specify those details directly,
  and existing confirmation already accepts them.

## Consequences

The frontend can review any returned catalogue alternative without another model call. The
server remains authoritative for saved nutrition. A small additive API field is generated into
the TypeScript contracts. The daily log and summary UI remain scheduled for TASK-3.4.
