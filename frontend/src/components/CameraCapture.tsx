"use client";

import Image from "next/image";
import { useEffect, useRef, useState, type ChangeEvent } from "react";
import MealReviewCard, { SavedMeal } from "@/components/MealReviewCard";
import {
  compressImage,
  PHOTO_ACCEPT,
  validatePhotoFile,
  type PreparedPhoto,
} from "@/services/imageCompression";
import type { components } from "@/types/api.generated";

type ScanResponse = components["schemas"]["ScanResponse"];
type ApiErrorResponse = components["schemas"]["ApiErrorResponse"];
type ConfirmMealRequest = components["schemas"]["ConfirmMealRequest"];
type ConfirmMealResponse = components["schemas"]["ConfirmMealResponse"];
type RejectDishRequest = components["schemas"]["RejectDishRequest"];
type MealOperation = "scanning" | "rejecting" | "saving";

export default function CameraCapture() {
  const cameraInput = useRef<HTMLInputElement>(null);
  const galleryInput = useRef<HTMLInputElement>(null);
  const localUrl = useRef<string | null>(null);
  const activeOperation = useRef<AbortController | null>(null);

  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewFailed, setPreviewFailed] = useState(false);
  const [photoName, setPhotoName] = useState("");
  const [preparedPhoto, setPreparedPhoto] = useState<PreparedPhoto | null>(null);
  const [operation, setOperation] = useState<"preparing" | MealOperation | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);
  const [savedMeal, setSavedMeal] = useState<ConfirmMealResponse | "already_confirmed" | null>(null);
  const [expiredScan, setExpiredScan] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const busy = operation !== null;

  useEffect(() => () => {
    activeOperation.current?.abort();
    if (localUrl.current) URL.revokeObjectURL(localUrl.current);
  }, []);

  async function selectPhoto(event: ChangeEvent<HTMLInputElement>) {
    const selectedFile = event.currentTarget.files?.[0];
    event.currentTarget.value = "";
    if (!selectedFile || activeOperation.current) return;

    if (localUrl.current) URL.revokeObjectURL(localUrl.current);
    localUrl.current = null;
    setPreviewUrl(null);
    setPreviewFailed(false);
    setPreparedPhoto(null);
    setResult(null);
    setSavedMeal(null);
    setExpiredScan(false);
    setError(null);

    let file: File;
    try {
      file = validatePhotoFile(selectedFile);
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Không thể đọc ảnh đã chọn.");
      return;
    }

    const url = URL.createObjectURL(file);
    localUrl.current = url;
    setPreviewUrl(url);
    setPhotoName(file.name);

    const controller = new AbortController();
    activeOperation.current = controller;
    setOperation("preparing");
    try {
      const photo = await compressImage(file, url);
      if (!controller.signal.aborted) setPreparedPhoto(photo);
    } catch (failure) {
      if (!controller.signal.aborted) {
        setError(failure instanceof Error ? failure.message : "Không thể chuẩn bị ảnh.");
      }
    } finally {
      if (!controller.signal.aborted) setOperation(null);
      if (activeOperation.current === controller) activeOperation.current = null;
    }
  }

  async function sendMealRequest(
    action: MealOperation,
    path: string,
    body: FormData | ConfirmMealRequest | RejectDishRequest,
  ) {
    if (activeOperation.current) return;

    const controller = new AbortController();
    activeOperation.current = controller;
    setOperation(action);
    setError(null);

    try {
      const multipart = body instanceof FormData;
      const response = await fetch(path, {
        method: "POST",
        headers: multipart ? undefined : { "Content-Type": "application/json" },
        body: multipart ? body : JSON.stringify(body),
        signal: controller.signal,
      });
      const payload = await response.json().catch(() => null);
      if (controller.signal.aborted) return;

      if (!response.ok) {
        const apiError = payload as ApiErrorResponse | null;
        if (action !== "scanning" && apiError?.error?.code === "scan_confirmed") {
          setSavedMeal("already_confirmed");
          return;
        }
        if (action !== "scanning" && (apiError?.error?.code === "scan_not_found" || apiError?.error?.code === "scan_image_missing")) {
          setExpiredScan(true);
        }
        setError(typeof apiError?.error?.message === "string"
          ? apiError.error.message
          : action === "saving" ? "Không thể lưu bữa ăn lúc này. Vui lòng thử lại."
            : "Không thể quét ảnh lúc này. Vui lòng thử lại.");
        return;
      }

      if (action === "saving") {
        const meal = payload as ConfirmMealResponse | null;
        if (!meal || typeof meal.meal_id !== "string" || typeof meal.confirmed_calories !== "number") {
          setError("Không nhận được kết quả lưu bữa ăn hợp lệ. Vui lòng thử lại.");
        } else {
          setSavedMeal(meal);
        }
      } else {
        const scan = payload as ScanResponse | null;
        if (!scan || typeof scan.scan_id !== "string") {
          setError("Không nhận được kết quả hợp lệ. Vui lòng thử lại.");
        } else {
          setResult(scan);
          setExpiredScan(false);
        }
      }
    } catch {
      if (!controller.signal.aborted) {
        setError("Không thể kết nối máy chủ. Vui lòng kiểm tra kết nối và thử lại.");
      }
    } finally {
      if (!controller.signal.aborted) setOperation(null);
      if (activeOperation.current === controller) activeOperation.current = null;
    }
  }

  function scanPhoto(usePhotoAnyway = false) {
    if (!preparedPhoto || savedMeal || (result && !expiredScan && !usePhotoAnyway)) return;
    const form = new FormData();
    form.append("image", preparedPhoto.file);
    if (usePhotoAnyway) form.append("use_photo_anyway", "true");
    void sendMealRequest("scanning", "/api/v1/meals/scan", form);
  }

  function rejectDish(dishId: string) {
    if (!result || expiredScan || savedMeal) return;
    void sendMealRequest("rejecting", `/api/v1/meals/scan/${encodeURIComponent(result.scan_id)}/reject`, {
      rejected_dish_id: dishId,
    });
  }

  function confirmMeal(selection: ConfirmMealRequest) {
    if (!result || expiredScan || savedMeal) return;
    void sendMealRequest("saving", "/api/v1/meals/confirm", selection);
  }

  let status = "Chụp ảnh hoặc chọn ảnh món ăn từ thiết bị của bạn.";
  if (operation === "preparing") status = "Đang chuẩn bị ảnh…";
  else if (operation === "scanning") status = "Đang nhận diện món ăn…";
  else if (operation === "rejecting") status = "Đang nhận diện lại món ăn…";
  else if (operation === "saving") status = "Đang lưu bữa ăn…";
  else if (savedMeal) status = "Bữa ăn đã được xác nhận.";
  else if (result) status = "Đã nhận được kết quả quét.";
  else if (preparedPhoto) status = "Ảnh đã sẵn sàng. Kiểm tra ảnh rồi quét món ăn.";

  return (
    <section className="surface scan-card" aria-labelledby="scan-heading">
      <div className={`sample-photo${previewUrl ? " selected-photo" : ""}`}>
        {previewUrl ? (
          previewFailed ? (
            <div className="photo-unavailable">
              <span className="nav-icon nav-icon-camera" aria-hidden="true" />
              <p className="font-semibold break-all">{photoName}</p>
              <p className="text-muted text-sm">Không thể xem trước ảnh trên trình duyệt này.</p>
            </div>
          ) : (
            // Local object URLs must be displayed directly without the Next.js image proxy.
            <img
              key={previewUrl}
              src={previewUrl}
              alt="Ảnh món ăn đã chọn"
              className="capture-preview"
              onError={() => {
                if (localUrl.current === previewUrl) setPreviewFailed(true);
              }}
            />
          )
        ) : (
          <>
            <Image
              src="/meal-example.jpg"
              alt="Ảnh minh họa một tô bún mọc chụp cận cảnh"
              fill
              sizes="(min-width: 768px) 45vw, 100vw"
              className="object-cover"
            />
            <div className="photo-frame" aria-hidden="true">
              <span /><span /><span /><span />
            </div>
            <span className="photo-label">Ảnh minh họa</span>
          </>
        )}
      </div>

      <div className="scan-details">
        <h2 id="scan-heading" className="section-title">Quét món ăn</h2>
        <p id="capture-status" className="capture-status text-muted" role="status">
          {busy && <span className="scan-spinner" aria-hidden="true" />}
          {status}
        </p>
        {preparedPhoto && !result && (
          <p className="text-muted text-sm mt-2">
            {preparedPhoto.serverPreparation
              ? "Ảnh HEIC/HEIF sẽ được máy chủ xử lý."
              : `Ảnh đã nén · ${Math.ceil(preparedPhoto.file.size / 1000)} KB`}
          </p>
        )}
        {!result && error && <p className="scan-error" role="alert">{error}</p>}
        {savedMeal ? <SavedMeal meal={savedMeal} /> : result && (
          <MealReviewCard
            key={`${result.scan_id}:${result.source}:${result.status}:${result.dish_id}`}
            result={result}
            disabled={busy || expiredScan}
            scanning={operation === "scanning"}
            rejecting={operation === "rejecting"}
            saving={operation === "saving"}
            error={error}
            onConfirm={confirmMeal}
            onReject={rejectDish}
            onUsePhoto={() => scanPhoto(true)}
          />
        )}
        {expiredScan && preparedPhoto && !savedMeal && (
          <button type="button" className="primary-action mt-4 w-full" disabled={busy} onClick={() => scanPhoto()}>
            Quét lại ảnh
          </button>
        )}

        <input
          ref={cameraInput}
          type="file"
          accept="image/*"
          capture="environment"
          hidden
          disabled={busy}
          onChange={selectPhoto}
          aria-label="Chụp ảnh món ăn"
        />
        <input
          ref={galleryInput}
          type="file"
          accept={PHOTO_ACCEPT}
          hidden
          disabled={busy}
          onChange={selectPhoto}
          aria-label="Chọn ảnh món ăn"
        />

        <div className="mt-4 grid gap-3 sm:mt-5">
          {preparedPhoto && !result && (
            <button type="button" className="primary-action" disabled={busy} onClick={() => scanPhoto()}>
              {operation === "scanning" ? "Đang quét…" : error ? "Thử quét lại" : "Quét món ăn"}
            </button>
          )}
          <div className="grid gap-3 min-[360px]:grid-cols-2 md:grid-cols-1">
            <button
              type="button"
              className={previewUrl ? "secondary-action" : "primary-action"}
              disabled={busy}
              onClick={() => cameraInput.current?.click()}
            >
              {savedMeal ? "Chụp món mới" : previewUrl ? "Chụp lại" : "Chụp ảnh"}
            </button>
            <button
              type="button"
              className="secondary-action"
              disabled={busy}
              onClick={() => galleryInput.current?.click()}
            >
              {savedMeal ? "Chọn ảnh mới" : previewUrl ? "Chọn ảnh khác" : "Chọn ảnh"}
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
