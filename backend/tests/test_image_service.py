"""Exercise upload validation and JPEG preparation without a model call."""

from io import BytesIO
from random import Random

import pytest
from PIL import Image

from backend.app.services.image_service import ImageTooLargeError, ImageValidationError, prepare_image


def encode(image, format, **options):
    with BytesIO() as buffer:
        image.save(buffer, format=format, **options)
        return buffer.getvalue()


@pytest.mark.parametrize(("mime_type", "format"), [
    ("image/jpeg", "JPEG"),
    ("image/png", "PNG"),
    ("image/webp", "WEBP"),
    ("image/heic", "HEIF"),
    ("image/heif", "HEIF"),
])
def test_supported_uploads_become_baseline_rgb_jpeg(mime_type, format):
    options = {"progressive": True} if format == "JPEG" else {}
    raw = encode(Image.new("RGB", (640, 480), "red"), format, **options)
    result = prepare_image(raw, mime_type)

    assert result.mime_type == "image/jpeg"
    assert result.size_bytes == len(result.data) <= 300_000
    with Image.open(BytesIO(result.data)) as jpeg:
        assert jpeg.format == "JPEG"
        assert jpeg.mode == "RGB"
        assert not jpeg.info.get("progressive")
        assert jpeg.size == (result.width, result.height) == (640, 480)


@pytest.mark.parametrize(("dimensions", "expected"), [
    ((2000, 1500), (1024, 768)),
    ((200, 100), (560, 280)),
    ((1024, 280), (1024, 280)),
    ((280, 280), (280, 280)),
])
def test_resizes_within_dimension_limits_preserving_aspect_ratio(dimensions, expected):
    result = prepare_image(encode(Image.new("RGB", dimensions), "PNG"), "image/png")
    with Image.open(BytesIO(result.data)) as jpeg:
        assert jpeg.size == (result.width, result.height) == expected


def test_jpeg_byte_limit_holds_for_high_detail_image():
    dimensions = (1024, 1024)
    photo = Image.frombytes("RGB", dimensions, Random(7).randbytes(1024 * 1024 * 3))
    assert len(encode(photo, "JPEG", quality=80)) > 300_000

    result = prepare_image(encode(photo, "PNG"), "image/png")

    assert result.size_bytes == len(result.data) <= 300_000
    with Image.open(BytesIO(result.data)) as jpeg:
        jpeg.load()
        assert jpeg.width == jpeg.height
        assert 280 <= jpeg.width <= 1024


def test_applies_exif_rotation_and_strips_private_metadata():
    photo = Image.new("RGB", (640, 400), "blue")
    photo.paste("red", (0, 0, 320, 400))
    exif = Image.Exif()
    exif[274] = 6  # Rotate 90 degrees clockwise for display.
    exif[315] = "Test owner"
    raw = encode(photo, "JPEG", exif=exif, comment=b"Private comment")

    result = prepare_image(raw, "image/jpeg")

    with Image.open(BytesIO(result.data)) as jpeg:
        assert jpeg.size == (400, 640)
        assert jpeg.getpixel((200, 100))[0] > 200
        assert jpeg.getpixel((200, 550))[2] > 200
        assert not jpeg.getexif()
        assert "comment" not in jpeg.info


def test_transparent_png_uses_white_background():
    raw = encode(Image.new("RGBA", (320, 320), (0, 0, 0, 0)), "PNG")
    result = prepare_image(raw, "image/png")
    with Image.open(BytesIO(result.data)) as jpeg:
        assert jpeg.getpixel((160, 160)) == (255, 255, 255)


@pytest.mark.parametrize(("data", "mime_type"), [(b"", "image/jpeg"), (b"text", "image/jpeg"),
                                                (b"text", "text/plain"), (b"text", None)])
def test_invalid_or_missing_upload_is_rejected(data, mime_type):
    with pytest.raises(ImageValidationError):
        prepare_image(data, mime_type)


def test_declared_type_must_match_actual_image():
    png = encode(Image.new("RGB", (320, 320)), "PNG")
    with pytest.raises(ImageValidationError):
        prepare_image(png, "image/jpeg")


def test_rejects_truncated_jpeg():
    raw = encode(Image.new("RGB", (640, 480)), "JPEG")
    with pytest.raises(ImageValidationError):
        prepare_image(raw[:len(raw) // 2], "image/jpeg")


def test_rejects_animated_png():
    frames = [Image.new("RGB", (320, 320), color) for color in ("red", "blue")]
    raw = encode(frames[0], "PNG", save_all=True, append_images=frames[1:], duration=100)
    with pytest.raises(ImageValidationError, match="single frame"):
        prepare_image(raw, "image/png")


def test_rejects_image_too_wide_to_fit():
    raw = encode(Image.new("RGB", (1025, 280)), "PNG")
    with pytest.raises(ImageValidationError, match="aspect ratio"):
        prepare_image(raw, "image/png")


def test_rejects_upload_over_15_mb():
    with pytest.raises(ImageTooLargeError, match="15 MB"):
        prepare_image(bytes(15_000_001), "image/jpeg")


def test_rejects_source_over_50_megapixels():
    raw = encode(Image.new("1", (10_000, 5_001)), "PNG")
    assert len(raw) < 15_000_000
    with pytest.raises(ImageTooLargeError, match="50 megapixels"):
        prepare_image(raw, "image/png")
