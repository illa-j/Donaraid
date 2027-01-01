import asyncio
import hashlib
import io
import warnings

from PIL import Image, ImageOps

from domain.constants.generation_images import (
    ALLOWED_GENERATION_IMAGE_FORMATS,
    GENERATION_IMAGE_CONTENT_TYPE,
    GENERATION_IMAGE_JPEG_QUALITY,
    MAX_GENERATION_IMAGE_BYTES,
    MAX_GENERATION_IMAGE_DIMENSION,
    MAX_GENERATION_IMAGE_PIXELS,
    MIN_GENERATION_IMAGE_DIMENSION,
)
from domain.entities import NormalizedImage
from domain.exceptions import ValidationError
from ports.services import GenerationImageProcessorInterface


class PillowGenerationImageProcessor(GenerationImageProcessorInterface):
    """Validates the real image format and normalizes it for direct job input."""

    def __init__(
        self,
        *,
        max_bytes: int = MAX_GENERATION_IMAGE_BYTES,
        max_dimension: int = MAX_GENERATION_IMAGE_DIMENSION,
        min_dimension: int = MIN_GENERATION_IMAGE_DIMENSION,
        max_pixels: int = MAX_GENERATION_IMAGE_PIXELS,
    ) -> None:
        self.max_bytes = max_bytes
        self.max_dimension = max_dimension
        self.min_dimension = min_dimension
        self.max_pixels = max_pixels

    async def normalize(
        self, data: bytes, *, content_type: str | None = None
    ) -> NormalizedImage:
        return await asyncio.to_thread(
            self._normalize_sync, data, content_type=content_type
        )

    def _normalize_sync(
        self, data: bytes, *, content_type: str | None = None
    ) -> NormalizedImage:
        del content_type  # Client MIME is untrusted; Pillow detects the format.
        if not data:
            raise ValidationError("image", "Choose a non-empty image file.")
        if len(data) > self.max_bytes:
            limit_mb = self.max_bytes // (1024 * 1024)
            raise ValidationError("image", f"Image must be {limit_mb} MB or smaller.")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(data)) as opened:
                    if opened.format not in ALLOWED_GENERATION_IMAGE_FORMATS:
                        raise ValidationError("image", "Use a PNG, JPG or WebP image.")
                    if getattr(opened, "n_frames", 1) > 1 or getattr(
                        opened, "is_animated", False
                    ):
                        raise ValidationError(
                            "image", "Animated images are not supported."
                        )
                    width, height = opened.size
                    if width < self.min_dimension or height < self.min_dimension:
                        raise ValidationError(
                            "image",
                            "Image must be at least "
                            f"{self.min_dimension}x{self.min_dimension} pixels.",
                        )
                    if width * height > self.max_pixels:
                        raise ValidationError(
                            "image", "Image dimensions are too large."
                        )
                    opened.load()
                    image = ImageOps.exif_transpose(opened)
                    if image.mode in ("RGBA", "LA") or (
                        image.mode == "P" and "transparency" in image.info
                    ):
                        rgba = image.convert("RGBA")
                        background = Image.new("RGB", rgba.size, (255, 255, 255))
                        background.paste(rgba, mask=rgba.getchannel("A"))
                        image = background
                    else:
                        image = image.convert("RGB")
                    if max(image.size) > self.max_dimension:
                        image.thumbnail(
                            (self.max_dimension, self.max_dimension),
                            Image.Resampling.LANCZOS,
                        )
                    output = io.BytesIO()
                    image.save(
                        output,
                        format="JPEG",
                        quality=GENERATION_IMAGE_JPEG_QUALITY,
                        optimize=True,
                        progressive=True,
                    )
                    normalized = output.getvalue()
                    final_width, final_height = image.size
        except ValidationError:
            raise
        except (
            Image.UnidentifiedImageError,
            Image.DecompressionBombError,
            OSError,
            ValueError,
        ) as exc:
            raise ValidationError("image", "Could not read that image file.") from exc
        return NormalizedImage(
            data=normalized,
            content_type=GENERATION_IMAGE_CONTENT_TYPE,
            width=final_width,
            height=final_height,
            sha256=hashlib.sha256(normalized).hexdigest(),
        )
