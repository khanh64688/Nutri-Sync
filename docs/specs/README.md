# Component Specs

One spec per component: what it does, its inputs and outputs, rules, failure behaviour and
tests. Specs describe **how the system works** and are the source of truth for behaviour; the
[architecture overview](../architecture.md) shows how they fit together, and
[ADRs](../adr/) record why.

Rules:
- Every behaviour change updates the relevant spec in the same change (ADR → plan → spec →
  code; see `AGENTS.md`).
- Each spec states its status: **Implemented**, **Partially implemented** or **Planned**.
  Planned specs are the design to build against; update them if the build deviates.
- Written in English; user-facing UI text is quoted in Vietnamese.

| Spec | Component | Status | Task |
| --- | --- | --- | --- |
| [catalogue](catalogue.md) | Dish catalogue `nutrition_ref.json` | Implemented | TASK-0.1, 0.3 |
| [data-contract](data-contract.md) | Pydantic models `schemas.py` | Partially implemented | TASK-1.1 (+1.6, 1.7) |
| [configuration](configuration.md) | Settings `config.py` / `.env` | Partially implemented | TASK-1.3, 1.5 (+1.6) |
| [vlm-engine](vlm-engine.md) | VLM providers, engine, prompts | Implemented | TASK-1.2, 1.3 |
| [jev-service](jev-service.md) | Jev typed decisions | Implemented | TASK-1.6 |
| [scan-pipeline](scan-pipeline.md) | Jev → VLM orchestration | Implemented | TASK-1.7 |
| [nutrition-resolver](nutrition-resolver.md) | Deterministic calorie/macro calculation | Implemented | TASK-2.2 |
| [image-service](image-service.md) | Server-side image normalisation | Implemented | TASK-2.1 |
| [api](api.md) | FastAPI endpoints | Scan, review, confirm and daily journal reads implemented | TASK-2.3, 3.3, 3.4 |
| [persistence](persistence.md) | Database tables | Implemented | TASK-2.4 |
| [frontend](frontend.md) | Mobile web app | Implemented (photo scanning, meal review/save and daily journal) | TASK-3.1–3.4 |
| [evaluation](evaluation.md) | Benchmark dataset, scripts, metrics | Implemented (saved runs, offline metrics/charts and experimental report) | TASK-0.2, 1.4, 1.5, 4.1–4.3 |
