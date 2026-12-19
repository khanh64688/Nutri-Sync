# ADR 0030: Normalize uploads to Jev-compatible JPEG

- **Status:** Accepted
- **Date:** 2026-12-17
- **Plan:** [Plan 0030](../plan/0030-normalize-uploads-to-jev-jpeg.md)

## Context

TASK-2.1 originally specified WebP output. [TypeSafe's image limits](https://docs.typesafe.ai/images#limits)
require JPEG or PNG and a minimum of 280 pixels on both sides. The project also needs to accept
phone uploads in HEIC format.

## Decision

Validate JPEG, PNG, WebP, and HEIC/HEIF uploads with Pillow and `pillow-heif`. Apply EXIF orientation
and encode an RGB baseline JPEG with no source metadata. Preserve aspect ratio within 280–1024
pixels per side and cap output at 300,000 bytes. Upscale when required by the minimum dimension.
Reject images whose aspect ratio cannot fit. Cap input at 15 MB and 50 megapixels before decoding
pixels. Keep the service in memory for the scan endpoint to call.

## Alternatives considered

A separate WebP copy would need a second encode and would complicate the scan session. Padding an
extremely wide or tall image would add a large blank area to the model input.

## Consequences

Jev and VLM can receive the same prepared JPEG. The image service can reject invalid uploads before
the scan pipeline makes model calls. Saved benchmark runs retain their original preparation policy.
