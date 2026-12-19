# ADR 0043: Implement camera capture and scan submission

- **Status:** Proposed
- **Date:** 2026-12-19
- **Plan:** [Plan 0043](../plan/0043-implement-camera-capture-and-scan.md)

## Context

TASK-3.2 makes the existing scan screen functional on phones and desktops. The meal API
already accepts multipart image uploads and returns a typed scan result. Client-side
compression should limit uploads to 500 KB, with a target of 500 ms.

## Decision

Use separate native file inputs for rear-camera capture and gallery selection. Display a
local preview as soon as the user selects a photo. Before submission, resize browser-decodable
photos with Canvas to an upright JPEG with a longest side of at most 1024 px and progressively
lower the encoding quality if needed to stay within 500,000 bytes. Keep the aspect ratio and
composite transparency on white. When the browser cannot decode HEIC/HEIF, allow the original
file up to the API's 15 MB limit and inform the user that the server will prepare it.

Send the prepared file only when the user explicitly requests a scan, using the existing
same-origin multipart endpoint. Disable duplicate submissions while scanning. Show the returned
dish, estimated nutrition, retake reason or unsupported/uncertain outcome, with recoverable
errors in Vietnamese. Keep the typed scan result in the client for the subsequent review flow.

Use a development-only Playwright browser test with a fake recognition API to verify the full
interaction and upload without incurring model charges.

## Alternatives considered

- A live camera stream would require camera permissions and additional capture controls.
- A bundled HEIC decoder would increase client download size and add decoding work on phones.
  The backend already supports HEIC/HEIF.
- Submitting immediately on file selection would skip the user's opportunity to inspect the
  photo before a potentially billed scan.

## Consequences

Users can capture or upload photos and see real scan results before TASK-3.3 implements meal
correction and confirmation. Browser-decodable photos have a bounded upload size. HEIC/HEIF
files decoded by the server are an exception to the client size and timing targets. Actual
compression latency depends on the device and must be checked on physical phones.
