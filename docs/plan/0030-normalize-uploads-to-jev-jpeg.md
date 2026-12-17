# Plan 0030: Normalize uploads to Jev-compatible JPEG

- **ADR:** [ADR 0030](../adr/0030-normalize-uploads-to-jev-jpeg.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Prepare validated upload bytes as a still JPEG within the recognition and storage limits.

## Steps

- [x] Update the image service spec and downstream contracts.
- [x] Add tests at the upload preparation boundary for accepted formats, output limits, and invalid uploads.
- [x] Install and lock the HEIC decoder. Implement validation, orientation, resize, and JPEG encoding.
- [x] Run offline tests and update the task status and indexes.

## Files touched

`backend/app/services/image_service.py`, `backend/tests/test_image_service.py`, the scan response
schema description, `pyproject.toml`, `uv.lock`, upload and storage specs, architecture and PRD,
agent guidance, the ADR and plan indexes, and local `TODO.md`.

## Verification

`just test` passed 178 offline tests, including 22 image-service cases. All 60 benchmark photos
converted to JPEGs within the size limits in an offline smoke test. The largest was 278,149 bytes.
`uv lock --check --offline` passed.
