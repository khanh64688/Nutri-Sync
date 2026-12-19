# Spec: Mobile web frontend

- **Status:** Implemented (TASK-3.1–3.4, app shell, photo scanning, meal review/save and daily
  journal). Physical-device validation remains pending.
- **Location:** `frontend/` — Next.js / React + Tailwind CSS, TypeScript
- **Talks to:** [API](api.md)

## Principles

Mobile-first, touch-friendly, Vietnamese UI text, confirm a meal within 3 taps after the
result appears; recalculate calories locally without calling the AI again.

## Project and layout (TASK-3.1)

- Next.js App Router under `src/app/`, with TypeScript and Tailwind CSS. npm manages the
  frontend dependencies separately from the Python environment. The development and build
  scripts use Next.js's webpack compiler. Next.js's generated agent instructions are disabled
  so repository guidance stays in the root `AGENTS.md`.
- `/` is the scan entry screen and `/nhat-ky` is the daily meal log entry screen. The root
  layout shares branding, navigation and a responsive content container. Navigation is at
  the bottom on phones and in the header on larger screens.
- Vietnamese document language, visible keyboard focus, targets at least 44 CSS px high,
  responsive spacing and support for viewport safe-area insets. Content wraps at 320 CSS px
  without horizontal scrolling.
- The scan entry screen provides photo guidance and the camera and upload workflow below.
  The log screen displays persisted meals and nutrition totals for a selected day.
- Install frontend dependencies with `npm ci` in `frontend/`. From the repository root,
  `just frontend` starts the development server in the foreground on port 3000. Use
  `just frontend 3001` for another port and Ctrl+C to stop it. Run `npm run typecheck`
  and `npm run build` in `frontend/`.
- Verified in Chrome and WebKit with mobile emulation and desktop widths; physical-device
  validation remains pending.

## Deployment and API proxy

- `just docker-up --build` starts the frontend, backend and PostgreSQL. The frontend image
  uses Next.js standalone production output, listens on container port 3000, and serves its
  static assets. Compose publishes it on `FRONTEND_BIND_HOST` (default `127.0.0.1`) and
  `FRONTEND_PORT` (default 3000); it waits for the backend health check before starting.
- Browser API requests use relative URLs under `/api/v1/`. Next.js forwards the method,
  path, query, request body, and upstream response through an external rewrite. The backend
  origin defaults to `http://127.0.0.1:8000` for local development and is set to
  `http://backend:8000` when building the Compose frontend image.
- The proxy buffers up to 16 MiB per request, above FastAPI's image plus multipart limit.
  Its upstream timeout defaults to 120 seconds (`BACKEND_PROXY_TIMEOUT_MS`). Production
  proxy configuration is resolved at build time; rebuild the image after changing it.
- To develop with hot reload against the Compose backend, run `just docker-up backend` and
  `just frontend`. For a different local backend origin or proxy timeout, set the environment
  in `frontend/.env.local` using `frontend/.env.example` as a template.
- For physical-phone testing on the same network, set `FRONTEND_BIND_HOST=0.0.0.0` in the
  root `.env` and visit the host's LAN address and frontend port. The API stays same-origin.

## Screens and components

### Camera capture (TASK-3.2) — `components/CameraCapture.tsx`, `services/imageCompression.ts`
- **"Chụp ảnh"** opens a native file input with `capture="environment"` for the rear camera;
  **"Chọn ảnh"** opens a separate gallery/file input. Both accept JPEG, PNG, WebP and HEIC/HEIF.
  Desktop browsers use the file picker. Show an immediate local preview, preserving the whole photo.
- Client-side Canvas compression targets ≤ 500,000 bytes in < 500 ms before upload. Validate the
  file type, non-empty content and 15 MB input size. Resize browser-decodable photos to at most
  1024 px along the longest edge without cropping, composite transparency on white, and encode
  JPEG at decreasing quality until the size limit is met. Server-side preparation still applies.
- When the browser cannot decode HEIC/HEIF, show a filename and a notice if local preview is
  unavailable. Permit sending the original file (up to 15 MB) for server preparation. This
  compatibility path is outside the client compression and timing targets.
- After preview and preparation, **"Quét món ăn"** submits the file as `image` in multipart
  form data to `/api/v1/meals/scan`. Display a scanning animation and disable duplicate
  submissions and photo replacement until the request finishes. Leaving the screen aborts the
  client request and releases preview resources.
- Pass the returned scan result to the meal review and retake flow. A failed scan can be retried
  using the prepared photo. The backend provides all catalogue nutrition values for review.
- Offline verification: from `frontend/`, run `npx playwright install chromium webkit` once,
  then `npm run test:scan` for Chromium or `npm run test:scan -- --webkit` for WebKit.
  The tests launch a local fake backend, so they never call recognition providers.
- Verified with Chromium and WebKit mobile emulation on Windows. A 12 MP example photo
  compressed to 133 KB in 114 ms and 136 KB in 207 ms, respectively, measured from file
  selection to scan readiness. Physical-phone camera and timing validation remains pending.

### Retake (TASK-3.3)
Shown when `needs_retake` is true: reason ("Ảnh bị mờ", "Ảnh quá tối", "Không nhận ra món ăn",
"Có nhiều món trong ảnh"), buttons **"Chụp lại"** and **"Dùng ảnh này"** (re-sends with
`use_photo_anyway=true` using the prepared photo). The returned scan replaces the previous result.

### Confirmation — `components/MealReviewCard.tsx` (TASK-3.3)
- Show the recognized dish, calorie range (e.g. "520 – 650 kcal"), and macros. For soup dishes
  show a notice about the wider uncertainty range.
- **"Sai món"** opens the available Jev alternatives. Selecting an alternative starts with the
  standard portion and no extra toppings, using its catalogue review option. **"Không phải các
  món này"** rejects the displayed dish via `/scan/{scan_id}/reject`. Show a loading state while
  the VLM re-scans the stored photo, then initialize the new response. If the result is uncertain,
  show the returned notice and allow a new photo.
- Portion selector `[ Nhỏ ] [ Vừa ] [ Lớn ]` and topping toggles use catalogue review options.
  Initialize the recognized dish from `nutrition_estimation.portion_applied` and `applied_toppings`.
  Update the calorie range and macros instantly using the [resolver formula](nutrition-resolver.md#formula),
  with no new recognition or network request for local edits.
- Unsupported dish: dish name and **"Chưa hỗ trợ tính calo"**. If the user chooses to enter
  their own calorie value (`custom_calories`, 0–5000 kcal), they may save without a catalogue
  portion or macros. No estimate is shown for these dishes.
- **"Xác nhận & Lưu"** submits the selected dish ID, portion and topping IDs to `/meals/confirm`.
  The server recalculates and saves the meal. Show its confirmed details and a saved state, with
  the existing camera and gallery controls for another meal. Disable controls during scan, reject,
  and confirmation requests. Preserve the review after a recoverable error. Already-confirmed
  scans show a saved notice and expired scans allow an explicit new scan of the same photo.
- Offline verification: `npm run test:scan` and `npm run test:scan -- --webkit` exercise the review
  flow with a fake API. `npm run test:review` compares all supported portion/topping combinations
  with the Python resolver (requires the project Python environment).
- Both mobile browser emulations passed the review flow at 320 CSS px. The local calculation
  matched the server resolver for all 1,056 selections across 30 catalogue dishes. See
  [ADR 0044](../adr/0044-implement-meal-review-and-confirmation.md).

### Daily log — `components/DailyLogDashboard.tsx` (TASK-3.4)
- Read `/api/v1/meals` with the device's local date and IANA time zone. Show today by default
  with previous/next day controls and a date picker for earlier meals. Display saved dish names,
  local times, portions, toppings, confirmed calories and available macros. Show saved notes
  when present and identify meals with manually entered calories or missing macro data.
- Show total daily calories, meal count and calorie progress against an editable calorie goal.
  The initial goal is 2,000 kcal and can be changed to a positive integer. Persist the goal
  in the browser's local storage without changing saved nutrition.
- Show protein, carbohydrates and fat in grams with a proportional chart of known grams.
  If any meal lacks macros, indicate that the summary is incomplete. Empty days show zero
  intake and an action to scan a meal.
- Fetch fresh records on entry to the journal and when it regains focus. Provide explicit refresh,
  loading and retry states. Abort superseded date requests so an old response cannot replace the
  selected day's data. After saving a meal, the receipt links directly to the journal.
- Offline verification: `npm run test:journal` for Chromium or `npm run test:journal -- --webkit`
  for WebKit. Both passed with mobile emulation, including the 320 CSS px layout, date navigation,
  goal persistence, retry, and returning to the journal after confirmation.

## Types

`src/types/api.generated.ts` is generated from the backend's OpenAPI schema
([data-contract](data-contract.md)) using `npm run generate:types` from `frontend/` with the
Python environment installed. Re-run the command after changing the API schema.

## Done criteria

Runs smoothly in mobile Chrome and Safari (iOS, Android); compression targets met; confirmation
within 3 taps.
