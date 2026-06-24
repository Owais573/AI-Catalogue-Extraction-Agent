"""Extraction Agent using LangChain + GPT-4o Vision.

Processes catalogue page images and extracts structured product data
using OpenAI's vision model with LangChain's structured output.
"""

import time
from typing import Optional

from PIL import Image
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from config.settings import Settings
from schemas.product_schema import PageExtraction
from utils.image_processor import ImageProcessor
from prompts.extraction_prompt import (
    EXTRACTION_SYSTEM_PROMPT,
    get_extraction_user_prompt,
)


class ExtractorAgent:
    """LangChain-powered agent for extracting product data from catalogue images."""

    def __init__(self, settings: Settings):
        """
        Initialize the extraction agent.

        Args:
            settings: Application settings with API key and model config.
        """
        self.settings = settings
        self.image_processor = ImageProcessor(
            max_dimension=settings.MAX_IMAGE_DIMENSION
        )

        # Initialize LangChain ChatOpenAI with GPT-4o Vision
        self.llm = ChatOpenAI(
            model=settings.MODEL_NAME,
            api_key=settings.OPENAI_API_KEY,
            max_tokens=settings.MAX_TOKENS,
            temperature=settings.TEMPERATURE,
        )

        # Bind structured output for guaranteed schema compliance
        self.structured_llm = self.llm.with_structured_output(PageExtraction)

    def extract_page(
        self,
        page_image: Image.Image,
        page_number: int,
        retry_count: Optional[int] = None,
    ) -> PageExtraction:
        """Extract product data from a single catalogue page image.

        Sends the page image to GPT-4o Vision with extraction prompts
        and returns structured product data.

        Args:
            page_image: PIL Image of the catalogue page.
            page_number: The page number (1-indexed).
            retry_count: Number of retry attempts. Uses settings default if None.

        Returns:
            PageExtraction with all products found on the page.

        Raises:
            Exception: If extraction fails after all retries.
        """
        if retry_count is None:
            retry_count = self.settings.RETRY_ATTEMPTS

        # Encode image for Vision API
        image_data_uri = self.image_processor.get_data_uri(
            page_image,
            format=self.settings.IMAGE_FORMAT.upper(),
        )

        # Build multimodal message
        messages = [
            SystemMessage(content=EXTRACTION_SYSTEM_PROMPT),
            HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": get_extraction_user_prompt(page_number),
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_data_uri,
                            "detail": "high",
                        },
                    },
                ]
            ),
        ]

        # Call with retry logic
        last_error = None
        for attempt in range(retry_count):
            try:
                result = self.structured_llm.invoke(messages)

                # Ensure page number is set correctly
                result.page_number = page_number

                return result

            except Exception as e:
                last_error = e
                if attempt < retry_count - 1:
                    wait_time = self.settings.RETRY_DELAY * (2 ** attempt)
                    print(
                        f"  ⚠ Attempt {attempt + 1} failed: {e}. "
                        f"Retrying in {wait_time:.1f}s..."
                    )
                    time.sleep(wait_time)

        raise Exception(
            f"Extraction failed after {retry_count} attempts. "
            f"Last error: {last_error}"
        )

    def extract_pages(
        self,
        pages: list[tuple[int, Image.Image]],
    ) -> list[PageExtraction]:
        """Extract products from multiple catalogue pages sequentially.

        Args:
            pages: List of (page_number, PIL.Image) tuples.

        Returns:
            List of PageExtraction results, one per page.
        """
        results = []

        for page_number, page_image in pages:
            print(f"\n  Processing page {page_number}...")

            try:
                extraction = self.extract_page(page_image, page_number)
                product_count = len(extraction.products)
                print(f"  ✓ Extractor Agent: Found {product_count} products")
                results.append(extraction)

            except Exception as e:
                print(f"  ✗ Extraction failed for page {page_number}: {e}")
                # Create empty extraction for failed pages
                results.append(
                    PageExtraction(page_number=page_number, products=[])
                )

        return results
