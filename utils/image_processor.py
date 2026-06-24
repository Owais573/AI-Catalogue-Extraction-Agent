"""Image processing utilities for GPT Vision API.

Handles image encoding, resizing, and optimization for
the OpenAI Vision API input requirements.
"""

import base64
import io
from PIL import Image


class ImageProcessor:
    """Handles image encoding and optimization for Vision API."""

    def __init__(self, max_dimension: int = 2048):
        """
        Initialize the image processor.

        Args:
            max_dimension: Maximum width or height in pixels.
                          Images larger than this will be resized
                          while maintaining aspect ratio.
        """
        self.max_dimension = max_dimension

    def resize_if_needed(self, image: Image.Image) -> Image.Image:
        """Resize image if it exceeds max dimensions.

        Maintains aspect ratio. Only downsizes, never upsizes.

        Args:
            image: PIL Image to potentially resize.

        Returns:
            Original or resized PIL Image.
        """
        width, height = image.size

        if width <= self.max_dimension and height <= self.max_dimension:
            return image

        # Calculate scale factor to fit within max_dimension
        scale = min(
            self.max_dimension / width,
            self.max_dimension / height,
        )

        new_width = int(width * scale)
        new_height = int(height * scale)

        return image.resize(
            (new_width, new_height),
            Image.Resampling.LANCZOS,
        )

    def encode_to_base64(
        self,
        image: Image.Image,
        format: str = "PNG",
        quality: int = 95,
    ) -> str:
        """Encode a PIL Image to a base64 string.

        Args:
            image: PIL Image to encode.
            format: Image format (PNG, JPEG, WEBP).
            quality: JPEG/WEBP quality (1-100). Ignored for PNG.

        Returns:
            Base64-encoded string of the image.
        """
        buffer = io.BytesIO()

        save_kwargs = {"format": format}
        if format.upper() in ("JPEG", "WEBP"):
            save_kwargs["quality"] = quality

        # Ensure RGB mode for JPEG
        if format.upper() == "JPEG" and image.mode == "RGBA":
            image = image.convert("RGB")

        image.save(buffer, **save_kwargs)
        buffer.seek(0)

        return base64.b64encode(buffer.read()).decode("utf-8")

    def prepare_for_vision(
        self,
        image: Image.Image,
        format: str = "PNG",
    ) -> str:
        """Full pipeline: resize + encode for Vision API.

        Args:
            image: PIL Image to prepare.
            format: Output image format.

        Returns:
            Base64-encoded string ready for the Vision API.
        """
        resized = self.resize_if_needed(image)
        return self.encode_to_base64(resized, format=format)

    def get_data_uri(
        self,
        image: Image.Image,
        format: str = "PNG",
    ) -> str:
        """Get a complete data URI for the image.

        Returns the full data:image/png;base64,... string
        needed for the OpenAI Vision API message content.

        Args:
            image: PIL Image to encode.
            format: Output image format.

        Returns:
            Data URI string for the Vision API.
        """
        b64 = self.prepare_for_vision(image, format=format)
        mime_type = f"image/{format.lower()}"
        return f"data:{mime_type};base64,{b64}"
