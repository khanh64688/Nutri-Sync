# Spec: Image service (server-side normalisation)

- **Status:** Implemented (TASK-2.1)
- **Location:** `backend/app/services/image_service.py`
- **Tests:** `backend/tests/test_image_service.py`
- **Libraries:** Pillow and `pillow-heif`
- **Decision:** [ADR 0030](../adr/0030-normalize-uploads-to-jev-jpeg.md)

## Role

Make every uploaded photo small and uniform before it reaches Jev or the VLM, to cut upload,
token and latency cost.

## Behaviour

1. `prepare_image(data, mime_type)` accepts `image/jpeg`, `image/png`, `image/webp`,
   `image/heic`, and `image/heif`. The decoded format must match the declared MIME type.
   Reject empty, corrupt, and multi-frame files. Check the 15,000,000-byte input limit and
   50,000,000-pixel decoded size limit before loading the pixels.
2. Apply EXIF orientation. Convert to RGB, compositing transparent pixels onto white.
3. Preserve aspect ratio with each side between 280 and 1024 px. Upscale only to meet the minimum.
   Reject an image whose aspect ratio cannot fit those dimensions.
4. Encode a baseline JPEG at quality 80. Reduce JPEG quality and, if necessary, dimensions
   within the same bounds until the file fits in 300,000 bytes.
5. Strip source metadata such as EXIF, GPS, and comments.
6. Return `PreparedImage` with `data`, `mime_type="image/jpeg"`, `width`, `height`, and a
   `size_bytes` property. Both recognizers can use the same bytes.

## Errors

| Case | Result |
| --- | --- |
| Empty, unsupported, mismatched, corrupt, multi-frame, or incompatible aspect ratio | `ImageValidationError` → API 400 |
| Byte or pixel limit exceeded | `ImageTooLargeError` (subclass of `ImageValidationError`) → API 413 |

## Storage

The scan endpoint stores the normalised JPEG under `UPLOAD_DIR` and keeps its relative filename
in the session. Confirmation or expiry releases the JPEG (see [persistence](persistence.md)).

## Tests

Verify accepted inputs, minimum and maximum dimensions, output under 300 KB for noisy images,
orientation and metadata handling, and rejection of invalid or oversized uploads.
