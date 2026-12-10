# Spec: Image service (server-side normalisation)

- **Status:** Planned (TASK-2.1)
- **Location:** `backend/app/services/image_service.py`
- **Tests:** `backend/tests/test_image_service.py`
- **Library:** Pillow (already a dependency)

## Role

Make every uploaded photo small and uniform before it reaches Jev or the VLM, to cut upload,
token and latency cost.

## Behaviour

1. Accept `image/jpeg`, `image/png`, `image/webp`, `image/heic` (HEIC needs a Pillow plugin —
   add with `just add` and an ADR if required). Check the actual file content, not only the
   declared MIME type.
2. Apply EXIF orientation, convert to RGB.
3. Resize so the long side ≤ 1024 px (never upscale).
4. Encode WebP, quality 80. If the result is > 300 KB, lower quality in steps (e.g. 70, 60)
   until ≤ 300 KB.
5. Strip metadata (EXIF/GPS) for privacy.
6. Return bytes, `mime_type="image/webp"`, width, height, size.

## Errors

| Case | Result |
| --- | --- |
| Unsupported or corrupt file | `ImageValidationError` → API 400 |
| File larger than an upload limit (e.g. 15 MB) | `ImageValidationError` → API 400 |

## Storage

The normalised image is saved under `UPLOAD_DIR` (git-ignored) only for the scan session, so a
"Sai món" re-scan can reuse it; deleted when the session expires
(see [persistence](persistence.md)).

## Known gap (found in ADR 0008)

Jev accepts only PNG/JPEG with each side 280–1568 px and rejects other images instead of
resizing them. WebP output (step 4) and "long side ≤ 1024 px, never upscale" (step 3) can break
that (WebP always; very small photos below 280 px). Before TASK-2.1, write an ADR to output
JPEG within Jev's limits (the VLMs accept JPEG too).

## Tests

JPEG/PNG/WebP inputs → WebP ≤ 1024 px and ≤ 300 KB; EXIF rotation honoured; metadata removed;
corrupt file and wrong type rejected.
