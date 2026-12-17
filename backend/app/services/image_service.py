"""Validate uploaded photos and prepare JPEGs for recognition."""

from io import BytesIO
from typing import Literal

from PIL import Image, ImageOps
from pillow_heif import register_heif_opener
from pydantic import BaseModel, Field

MAX_UPLOAD_BYTES = 15_000_000
MAX_UPLOAD_PIXELS = 50_000_000
MAX_JPEG_BYTES = 300_000
MIN_SIDE = 280
MAX_SIDE = 1024

_JPEG_QUALITIES = (80, 70, 60, 50, 40)
_FORMAT_BY_MIME_TYPE = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
    "image/heic": "HEIF",
    "image/heif": "HEIF",
}

register_heif_opener(thumbnails=False, depth_images=False, aux_images=False)


class ImageValidationError(ValueError):
    """An upload cannot be used as a scan photo."""


class ImageTooLargeError(ImageValidationError):
    """An upload exceeds an input or output size limit."""


class PreparedImage(BaseModel):
    """An upright JPEG ready for either recognizer."""

    data: bytes = Field(min_length=1, max_length=MAX_JPEG_BYTES)
    mime_type: Literal["image/jpeg"] = "image/jpeg"
    width: int = Field(ge=MIN_SIDE, le=MAX_SIDE)
    height: int = Field(ge=MIN_SIDE, le=MAX_SIDE)

    @property
    def size_bytes(self) -> int:
        return len(self.data)


def prepare_image(data: bytes, mime_type: str | None) -> PreparedImage:
    """Prepare one uploaded photo without disk or model access."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise ImageTooLargeError("The image upload exceeds 15 MB.")
    if not data:
        raise ImageValidationError("The image upload is empty.")
    media_type = (mime_type or "").partition(";")[0].strip().lower()
    image_format = _FORMAT_BY_MIME_TYPE.get(media_type)
    if image_format is None:
        raise ImageValidationError("The declared image MIME type is unsupported.")

    try:
        with Image.open(BytesIO(data), formats=[image_format]) as source:
            if source.width * source.height > MAX_UPLOAD_PIXELS:
                raise ImageTooLargeError("The source image exceeds 50 megapixels.")
            if getattr(source, "n_frames", 1) != 1:
                raise ImageValidationError("The uploaded photo must have a single frame.")
            short, long = sorted(source.size)
            if long * MIN_SIDE > short * MAX_SIDE:
                raise ImageValidationError("The image aspect ratio cannot fit the scan dimensions.")
            source.verify()

        # Pillow requires reopening the verified image before loading pixels.
        with Image.open(BytesIO(data), formats=[image_format]) as source:
            ImageOps.exif_transpose(source, in_place=True)
            photo = _resize_and_flatten(source)
    except ImageValidationError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ImageTooLargeError("The source image exceeds 50 megapixels.") from exc
    except (OSError, SyntaxError, ValueError, EOFError, RuntimeError) as exc:
        raise ImageValidationError("The image is corrupt or does not match its MIME type.") from exc

    return _encode_jpeg(photo)


def _resize_and_flatten(source: Image.Image) -> Image.Image:
    """Resize upright pixels and composite transparency before JPEG encoding."""
    short, long = sorted(source.size)
    scale = max(MIN_SIDE / short, min(1.0, MAX_SIDE / long))
    mode = "RGBA" if source.has_transparency_data else "RGB"
    photo = source if source.mode == mode else source.convert(mode)
    if scale != 1:
        size = (round(photo.width * scale), round(photo.height * scale))
        photo = photo.resize(size, Image.Resampling.LANCZOS, reducing_gap=2.0)
    if mode == "RGBA":
        background = Image.new("RGB", photo.size, "white")
        background.paste(photo, mask=photo.getchannel("A"))
        photo = background
    elif photo is source:
        photo = photo.copy()
    photo.info.clear()
    return photo


def _encode_jpeg(photo: Image.Image) -> PreparedImage:
    """Start at the preferred quality and shrink only if compression is insufficient."""
    minimum_scale = MIN_SIDE / min(photo.size)
    scale = 1.0
    while True:
        size = (round(photo.width * scale), round(photo.height * scale))
        image = photo if size == photo.size else photo.resize(size, Image.Resampling.LANCZOS)
        for quality in _JPEG_QUALITIES:
            with BytesIO() as buffer:
                image.save(buffer, format="JPEG", quality=quality, optimize=True)
                if buffer.tell() <= MAX_JPEG_BYTES:
                    return PreparedImage(data=buffer.getvalue(), width=image.width, height=image.height)
        if scale == minimum_scale:
            raise ImageTooLargeError("The JPEG cannot fit within 300 KB at the minimum dimensions.")
        scale = max(minimum_scale, scale * 0.85)
