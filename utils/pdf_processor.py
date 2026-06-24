"""PDF processing utilities using PyMuPDF.

Converts PDF catalogue pages into high-resolution images
suitable for GPT Vision analysis.
"""

from pathlib import Path
from typing import List, Tuple

import fitz  # PyMuPDF
from PIL import Image
import io


class PDFProcessor:
    """Handles PDF loading and page-to-image conversion."""

    def __init__(self, dpi: int = 300):
        """
        Initialize the PDF processor.

        Args:
            dpi: Resolution for page rendering. Higher = better quality
                 but larger images. 300 DPI is optimal for Vision API.
        """
        self.dpi = dpi
        self.zoom = dpi / 72  # PyMuPDF uses 72 DPI as base

    def get_page_count(self, pdf_path: str | Path) -> int:
        """Get the total number of pages in a PDF.

        Args:
            pdf_path: Path to the PDF file.

        Returns:
            Number of pages in the PDF.
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        doc = fitz.open(str(pdf_path))
        count = len(doc)
        doc.close()
        return count

    def extract_pages_as_images(
        self,
        pdf_path: str | Path,
        start_page: int = 0,
        end_page: int | None = None,
    ) -> List[Tuple[int, Image.Image]]:
        """Convert PDF pages to high-resolution PIL Images.

        Args:
            pdf_path: Path to the PDF file.
            start_page: First page to extract (0-indexed).
            end_page: Last page to extract (exclusive). None = all pages.

        Returns:
            List of (page_number, PIL.Image) tuples.
            page_number is 1-indexed for human readability.
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        doc = fitz.open(str(pdf_path))
        total_pages = len(doc)

        if end_page is None:
            end_page = total_pages

        # Clamp to valid range
        start_page = max(0, start_page)
        end_page = min(end_page, total_pages)

        results: List[Tuple[int, Image.Image]] = []

        for page_idx in range(start_page, end_page):
            page = doc.load_page(page_idx)

            # Render page at specified DPI
            matrix = fitz.Matrix(self.zoom, self.zoom)
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)

            # Convert pixmap to PIL Image
            img_data = pixmap.tobytes("png")
            image = Image.open(io.BytesIO(img_data))

            # page_number is 1-indexed for display
            results.append((page_idx + 1, image))

        doc.close()
        return results

    def extract_single_page(
        self,
        pdf_path: str | Path,
        page_number: int,
    ) -> Image.Image:
        """Extract a single page as a PIL Image.

        Args:
            pdf_path: Path to the PDF file.
            page_number: Page number to extract (1-indexed).

        Returns:
            PIL Image of the requested page.
        """
        pages = self.extract_pages_as_images(
            pdf_path,
            start_page=page_number - 1,
            end_page=page_number,
        )
        if not pages:
            raise ValueError(f"Page {page_number} not found in PDF.")
        return pages[0][1]
