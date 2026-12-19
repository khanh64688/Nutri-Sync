# ADR 0045: Implement the daily meal dashboard

- **Status:** Proposed
- **Date:** 2026-12-19
- **Plan:** [Plan 0045](../plan/0045-implement-daily-meal-dashboard.md)

## Context

TASK-3.4 needs to display meals saved by TASK-3.3, daily calorie progress and the three main
macronutrients. Persistence already stores confirmed meals and supports time intervals. The
frontend journal currently has no data connection. A local calendar day can cross UTC midnight,
and unsupported meals with manually entered calories have no macro estimates.

## Decision

Expose `GET /api/v1/meals`, accepting an ISO calendar date and IANA time zone. Return the day's
saved meals and nutrition summary together, calculated from the same loaded rows. Expose
`GET /api/v1/summary/daily` for the same summary without meal details and
`GET /api/v1/catalogue/dishes` for catalogue dish names and toppings. Use the stored confirmed
nutrition values and current catalogue topping names. Preserve missing macro values on meals and
count meals with incomplete macros in the summary.

Interpret dates using timezone-aware start-of-day and next-day boundaries and query the existing
half-open UTC interval. Default to today's date in `Asia/Ho_Chi_Minh` if the client omits the
parameters. Include `tzdata` to make IANA zones available on Windows and in containers.

Build a mobile-first `/nhat-ky` dashboard with the current local date selected, navigation to
other days, calorie progress against an editable goal, a macro chart by grams, and saved meal
details. The initial goal is an editable 2,000 kcal display value, persisted in the browser.
Fetch fresh data on arrival and after returning to the journal, and add a direct journal link
to the saved-meal receipt. Show empty, loading, and retry states.

## Alternatives considered

- Use UTC dates. Evening or morning meals could appear under the wrong local day.
- Fetch the meal list and aggregate in separate requests. A concurrent save could make the
  displayed count and totals disagree with the displayed meals.
- Store precomputed summaries or user goal preferences in new database tables. Deriving daily
  totals from confirmed meal rows and keeping the single user's goal in the browser avoids a
  Phase 1 schema migration.

## Consequences

The journal reflects meals already persisted, including those from before the new endpoints.
Reading the journal makes no recognition calls. Missing macro data is identified instead of
being displayed as an estimated value. The calorie goal is device-local and adjustable.
