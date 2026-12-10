# Spec: Mobile web frontend

- **Status:** Planned (TASK-3.1–3.4); `frontend/src/` contains empty folders only
- **Location:** `frontend/` — Next.js / React + Tailwind CSS, TypeScript
- **Talks to:** [API](api.md)

## Principles

Mobile-first, touch-friendly, Vietnamese UI text, confirm a meal within 3 taps after the
result appears; recalculate calories locally without calling the AI again.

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

`src/types/` mirrors the API models ([data-contract](data-contract.md)); generate from the
backend's OpenAPI schema where possible to avoid drift.

## Done criteria

Runs smoothly in mobile Chrome and Safari (iOS, Android); compression targets met; confirmation
within 3 taps.
