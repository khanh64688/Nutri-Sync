# Plan 0043: Implement camera capture and scan submission

- **ADR:** [ADR 0043](../adr/0043-implement-camera-capture-and-scan.md)
- **Status:** Done
- **Date:** 2026-12-19

## Goal

Complete TASK-3.2 so the user can capture or select a photo, preview it, and submit it for
recognition through the existing meal API.

## Steps

- [x] Update the frontend spec and architecture overview with the capture flow and format handling.
- [x] Implement client-side image preparation and bounded JPEG encoding.
- [x] Implement the camera/gallery controls, immediate preview, scan state and result display.
- [x] Add an offline browser test for capture, upload, compression, API outcomes and retry.
- [x] Verify the frontend and offline backend tests, record the findings, and update the indexes.

## Files touched

`frontend/src/services/imageCompression.ts`, `frontend/src/components/CameraCapture.tsx`,
`frontend/src/app/page.tsx`, `frontend/src/app/globals.css`, `frontend/package.json`,
`frontend/package-lock.json`, `frontend/tests/camera-capture.test.mjs`, the frontend spec,
architecture overview, spec index, `README.md`, `AGENTS.md`, ADR and plan indexes, and local
`TODO.md`.

## Verification

- `npm run test:scan` and `npm run test:scan -- --webkit` passed with Pixel 7 and iPhone 13
  mobile emulation on Windows. Cases cover JPEG/PNG/WebP, HEIC compatibility, invalid files,
  repeated selection, multipart upload, loading state, recognized/unsupported/uncertain/retake
  outcomes and retry after an API error.
- With a 4000 × 3000 JPEG, Chromium reduced 1,814,172 bytes to 132,680 bytes in 114 ms.
  WebKit reduced 1,793,749 bytes to 136,176 bytes in 207 ms. The output was 1024 × 768 in both
  browsers. Timing is measured from file selection to scan readiness on the development machine.
- `npm run test:proxy`, `npm run typecheck`, `npm run build` and `just test` passed (200 offline
  backend tests, one live test deselected).
- `just docker-up --build --wait` rebuilt and started all three healthy services. The frontend
  page returned HTTP 200, and the scan API returned HTTP 400 for a deliberately invalid image
  sent through the frontend proxy. No recognition providers were called.
- Physical-device camera and timing checks remain necessary. Live scan calls are billed and
  require the user's approval before automated verification.

## Follow-ups

TASK-3.3 implements the editable meal review, alternatives/reject, retake override and save.
TASK-3.4 implements the daily log.
