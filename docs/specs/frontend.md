# Spec: Mobile web frontend

- **Status:** Partially implemented (TASK-3.1 app shell, Compose deployment and API proxy);
  TASK-3.2–3.4 planned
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
- The scan entry screen provides photo guidance and indicates that capture is pending TASK-3.2.
  The log screen indicates that meal data is pending TASK-3.4. Neither screen queries the API yet.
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
- HTML5 Media Capture (rear camera) or gallery upload; instant preview.
- Client-side compression (Canvas / Web Worker) to ≤ 500 KB in < 500 ms before upload.
- Scanning animation while waiting for `/meals/scan`.

### Retake (TASK-3.3)
Shown when `needs_retake` is true: reason ("Ảnh bị mờ", "Ảnh quá tối", "Không nhận ra món ăn",
"Có nhiều món trong ảnh"), buttons **"Chụp lại"** and **"Dùng ảnh này"** (re-sends with
`use_photo_anyway=true`).

### Confirmation — `components/MealReviewCard.tsx` (TASK-3.3)
- Dish name and calorie range (e.g. "520 – 650 kcal"); warning text for soup dishes (wider
  range).
- **"Sai món"** → list of Jev's 2–3 alternatives; "Không phải các món này" → calls
  `/scan/{scan_id}/reject` and shows a loading state while the VLM re-scans.
- Portion selector `[ Nhỏ ] [ Vừa ] [ Lớn ]`; topping toggles from `available_toppings`; calorie
  range updates instantly using the [resolver formula](nutrition-resolver.md#formula).
- Unsupported dish: dish name + **"Chưa hỗ trợ tính calo"**, no number; optional manual calorie
  entry (`custom_calories`).
- **"Xác nhận & Lưu"** → `/meals/confirm`.

### Daily log — `components/DailyLogDashboard.tsx` (TASK-3.4)
Today's meals, calorie progress vs. a daily goal, macro breakdown (P/C/F) chart; refreshes
right after a meal is saved.

## Types

`src/types/api.generated.ts` is generated from the backend's OpenAPI schema
([data-contract](data-contract.md)) using `npm run generate:types` from `frontend/` with the
Python environment installed. Re-run the command after changing the API schema.

## Done criteria

Runs smoothly in mobile Chrome and Safari (iOS, Android); compression targets met; confirmation
within 3 taps.
