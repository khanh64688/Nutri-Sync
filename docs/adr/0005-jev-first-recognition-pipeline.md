# ADR 0005: Jev-first recognition pipeline with VLM fallback

- **Status:** Accepted (2026-12-08, by the user, before the 60-image evaluation — see
  "Acceptance" below)
- **Date:** 2026-12-08
- **Plan:** [docs/plan/0005-jev-first-recognition-pipeline.md](../plan/0005-jev-first-recognition-pipeline.md)

## Context

TypeSafe AI's **Jev** is a "decision model": it answers typed questions (Choice / Score) with
values guaranteed to come from the options given, at very low cost (~$0.042 per 1M input
tokens, output free; 70–500 ms on text, company-reported). Image input exists but is
**experimental** (opt-in header), TypeSafe says multimodal accuracy is lower than text, and
VisualJevBench found answers can be flipped by image manipulation (up to ~40% for geometric
transformations). No food or detection benchmark exists for it. The Python SDK
(`typesafe-sdk`) has reportedly had breaking changes in minor versions.

The calorie calculation needs only closed-set facts from `nutrition_ref.json`:
`dish_id` (1 of 30), portion (small / standard / large) and that dish's toppings (2–4 yes/no).
`standard_components` carry no nutrition values. These are exactly the kind of answers Jev
produces, and `ground_truth.json` labels all of them for the 60 benchmark images.

## Decision

```
photo → Jev call 1: food? usable photo? which dish (catalogue + "other")?
          ├─ unusable photo ─────────────► ask the user to retake (no VLM; "use anyway" option)
          ├─ "other" or low dish score ──► VLM (ADR 0002/0003 engine)
          └─ confident dish
               └► Jev call 2: portion + this dish's toppings
                    └► deterministic resolver ─► confirmation screen
                           └─ "sai món" ─► Jev's next 2–3 dishes ─► still wrong ─► VLM
                                           (VLM told which dish was rejected via context_notes)
Jev error / timeout ───────────────────────► VLM
```

- Jev's choices are built at runtime from `nutrition_ref.json`, so adding a dish needs no code.
- The VLM is never used to compute calories; both paths feed the same resolver input
  (dish, portion, toppings).
- **Dishes not in the catalogue: show the name only.** When the VLM recognizes a dish that is
  not in `nutrition_ref.json`, the app shows the VLM's dish name with "chưa hỗ trợ tính calo"
  (no calorie number) and logs the name so the catalogue can be extended. The VLM never
  estimates calories, keeping the PRD rule that calories come only from the table.

## Acceptance

The user accepted this architecture on 2026-12-08 without waiting for the evaluation. The
evaluation (TASK-1.5) therefore changes role: from go/no-go to **validation and tuning** —
measure accuracy, confident-wrong rate and hand-off rate on the 60 images and set the Jev
score thresholds from real data. The VLM fallback and the "wrong dish" button limit the impact
if Jev's image accuracy turns out weak. If the results are very poor, record that in a new ADR
that supersedes this one rather than silently changing course.

## Alternatives considered

- **VLM-only (current design):** simplest and stronger on images, but every scan pays VLM cost
  and latency.
- **Jev as a verifier only:** VLM recognizes, Jev cross-checks `dish_id` / toppings against the
  catalogue as text (Jev's strongest mode). Lower risk, smaller savings.
- **Jev photo check in parallel with the VLM:** no added latency, but no cost saving.
- **Three sequential Jev calls (validity → dish → toppings):** rejected in favour of merging
  validity and dish into one request to stay within the latency budget.

## Consequences

- If adopted: per-scan cost far below the $0.0008 target for ordinary photos; typed answers
  plug straight into the resolver.
- Main risk: **confident wrong dish** picked from the catalogue — only the user's "wrong dish"
  button would catch it. Mitigated with a dish-score threshold that routes to the VLM.
- Portion from a single 2D photo remains hard for any model; the confirmation screen covers it.
- Changes needed: new `jev_service.py` and `scan_pipeline.py`; additions
  to `schemas.py` (shared recognition result; `ScanResponse.source`, `alternatives`,
  `needs_retake`) and `config.py` (`TYPESAFE_API_KEY`, pinned `JEV_MODEL`, `JEV_ENABLED`,
  timeouts, thresholds); adjusted tasks 2.2, 2.3, 2.4, 3.3, 4.1, 4.2 (task list: `TODO.md`).

## Open questions

- Jev score thresholds (dish confidence, photo usable) — set from TASK-1.5 results.
