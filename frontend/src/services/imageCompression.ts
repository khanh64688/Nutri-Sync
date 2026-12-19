const MAX_INPUT_BYTES = 15_000_000;
const MAX_PIXELS = 50_000_000;
const MAX_OUTPUT_BYTES = 500_000;
const MAX_SIDE = 1024;
const MIN_SERVER_SIDE = 280;
const JPEG_QUALITIES = [0.82, 0.68, 0.54, 0.4, 0.25];

const MIME_BY_EXTENSION: Record<string, string> = {
  jpg: "image/jpeg",
  jpeg: "image/jpeg",
  png: "image/png",
  webp: "image/webp",
  heic: "image/heic",
  heif: "image/heif",
};

export const PHOTO_ACCEPT = "image/jpeg,image/png,image/webp,image/heic,image/heif,.jpg,.jpeg,.png,.webp,.heic,.heif";

export type PreparedPhoto = {
  file: File;
  serverPreparation: boolean;
};

export function validatePhotoFile(file: File): File {
  const extension = file.name.split(".").pop()?.toLowerCase() ?? "";
  const inferredType = MIME_BY_EXTENSION[extension];
  const mimeType = !file.type || file.type === "application/octet-stream"
    ? inferredType
    : file.type;

  if (!Object.values(MIME_BY_EXTENSION).includes(mimeType)) {
    throw new Error("Vui lòng chọn ảnh JPEG, PNG, WebP hoặc HEIC/HEIF.");
  }
  if (file.size === 0) {
    throw new Error("Tệp ảnh trống. Vui lòng chọn ảnh khác.");
  }
  if (file.size > MAX_INPUT_BYTES) {
    throw new Error("Ảnh vượt quá 15 MB. Vui lòng chọn ảnh nhỏ hơn.");
  }

  // Some file pickers omit the MIME type, notably for HEIC photos.
  return mimeType === file.type ? file : new File([file], file.name, { type: mimeType });
}

function encodeJpeg(canvas: HTMLCanvasElement, quality: number): Promise<Blob> {
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (blob?.type === "image/jpeg" && blob.size > 0) {
        resolve(blob);
      } else {
        reject(new Error("Không thể nén ảnh. Vui lòng chọn ảnh khác."));
      }
    }, "image/jpeg", quality);
  });
}

/** Prepare a validated file from its local object URL without changing its aspect ratio. */
export async function compressImage(file: File, previewUrl: string): Promise<PreparedPhoto> {
  const image = new Image();
  image.src = previewUrl;

  try {
    await image.decode();
  } catch {
    if (file.type === "image/heic" || file.type === "image/heif") {
      // The backend has a native HEIF decoder even when the browser does not.
      return { file, serverPreparation: true };
    }
    throw new Error("Không thể đọc ảnh. Vui lòng chọn hoặc chụp lại ảnh.");
  }

  const width = image.naturalWidth;
  const height = image.naturalHeight;
  if (!width || !height || width * height > MAX_PIXELS) {
    throw new Error("Kích thước ảnh không phù hợp. Vui lòng chọn ảnh khác.");
  }
  if (Math.max(width, height) * MIN_SERVER_SIDE > Math.min(width, height) * MAX_SIDE) {
    throw new Error("Ảnh quá dài hoặc quá hẹp. Vui lòng chụp lại toàn bộ món ăn.");
  }

  const scale = Math.min(1, MAX_SIDE / Math.max(width, height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  const context = canvas.getContext("2d", { alpha: false });
  if (!context) {
    throw new Error("Không thể chuẩn bị ảnh trên trình duyệt này.");
  }

  // Browser image decoding applies EXIF orientation. Canvas drops metadata and
  // avoids black backgrounds when converting transparent PNG or WebP to JPEG.
  context.fillStyle = "white";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(image, 0, 0, canvas.width, canvas.height);

  for (const quality of JPEG_QUALITIES) {
    const blob = await encodeJpeg(canvas, quality);
    if (blob.size <= MAX_OUTPUT_BYTES) {
      return {
        file: new File([blob], "meal.jpg", { type: "image/jpeg" }),
        serverPreparation: false,
      };
    }
  }
  throw new Error("Không thể nén ảnh xuống 500 KB. Vui lòng chọn ảnh khác.");
}
