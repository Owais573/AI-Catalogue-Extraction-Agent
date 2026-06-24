"""Tests for the AI Catalogue Extraction Agent.

Includes unit tests for individual components and an integration test
that runs the full pipeline (requires OPENAI_API_KEY).
"""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from schemas.product_schema import (
    TechnicalSpecs,
    ProductVariant,
    OptionalAccessory,
    Product,
    PageExtraction,
    ValidatedProduct,
)
from config.settings import Settings, get_settings
from utils.pdf_processor import PDFProcessor
from utils.image_processor import ImageProcessor
from services.excel_exporter import ExcelExporter


class TestProductSchema(unittest.TestCase):
    """Test Pydantic schema validation."""

    def test_technical_specs_defaults(self):
        """All fields should default to None."""
        specs = TechnicalSpecs()
        self.assertIsNone(specs.gas_power_kw)
        self.assertIsNone(specs.electric_power_kw)
        self.assertIsNone(specs.net_weight_kg)

    def test_technical_specs_with_values(self):
        """Should accept valid specification values."""
        specs = TechnicalSpecs(
            gas_power_kw=32.0,
            heat_output_kcal=27520.0,
            net_weight_kg=150.0,
            gross_weight_kg=180.0,
            package_dimensions_cm="120x90x95",
        )
        self.assertEqual(specs.gas_power_kw, 32.0)
        self.assertEqual(specs.package_dimensions_cm, "120x90x95")

    def test_product_creation(self):
        """Should create a valid product with all fields."""
        product = Product(
            product_name="Gas Cooking Range 6 Burners",
            model="LXG9F6PS",
            product_code="Cod. 13717300",
            category="Gas Cooking Range",
            description_en="Gas cooking range with 6 burners on open stand",
            price_eur=2450.0,
            specifications=TechnicalSpecs(gas_power_kw=42.0),
            variants=[
                ProductVariant(
                    model="LXG9F6PS/SC",
                    product_code="Cod. 13717310",
                    price_eur=2650.0,
                    description="Version with cupboard",
                )
            ],
            optional_accessories=[
                OptionalAccessory(
                    name="Stainless steel splashback",
                    code="Cod. 13799001",
                    price_eur=120.0,
                )
            ],
        )
        self.assertEqual(product.model, "LXG9F6PS")
        self.assertEqual(len(product.variants), 1)
        self.assertEqual(len(product.optional_accessories), 1)
        self.assertEqual(product.specifications.gas_power_kw, 42.0)

    def test_product_minimal(self):
        """Should create a product with only required fields."""
        product = Product(
            product_name="Test Product",
            model="TEST001",
            product_code="Cod. 00000000",
            category="Test",
        )
        self.assertIsNone(product.price_eur)
        self.assertEqual(len(product.variants), 0)
        self.assertEqual(len(product.optional_accessories), 0)

    def test_page_extraction(self):
        """Should create a page extraction with products."""
        extraction = PageExtraction(
            page_number=1,
            products=[
                Product(
                    product_name="Product A",
                    model="A001",
                    product_code="Cod. 11111111",
                    category="Gas Cooking Range",
                    price_eur=1500.0,
                ),
                Product(
                    product_name="Product B",
                    model="B001",
                    product_code="Cod. 22222222",
                    category="Oven",
                    price_eur=2000.0,
                ),
            ],
        )
        self.assertEqual(extraction.page_number, 1)
        self.assertEqual(len(extraction.products), 2)

    def test_validated_product(self):
        """Should create a validated product with confidence score."""
        vp = ValidatedProduct(
            product_name="Validated Product",
            model="VP001",
            product_code="Cod. 33333333",
            category="Gas Cooking Range",
            price_eur=1800.0,
            page_number=1,
            confidence_score=0.95,
            validation_notes=None,
        )
        self.assertEqual(vp.confidence_score, 0.95)
        self.assertFalse(vp.is_variant)
        self.assertFalse(vp.is_accessory)


class TestSettings(unittest.TestCase):
    """Test application settings."""

    def test_settings_creation(self):
        """Should create settings with defaults."""
        settings = Settings()
        self.assertEqual(settings.MODEL_NAME, "gpt-4o")
        self.assertEqual(settings.PDF_DPI, 300)
        self.assertEqual(settings.TEMPERATURE, 0.0)

    def test_settings_paths(self):
        """Data and output directories should be Path objects."""
        settings = Settings()
        self.assertIsInstance(settings.DATA_DIR, Path)
        self.assertIsInstance(settings.OUTPUT_DIR, Path)

    def test_settings_validate_missing_key(self):
        """Should raise ValueError for missing API key."""
        settings = Settings()
        settings.OPENAI_API_KEY = ""
        with self.assertRaises(ValueError):
            settings.validate()

    def test_settings_validate_placeholder_key(self):
        """Should raise ValueError for placeholder API key."""
        settings = Settings()
        settings.OPENAI_API_KEY = "your_openai_api_key_here"
        with self.assertRaises(ValueError):
            settings.validate()


class TestPDFProcessor(unittest.TestCase):
    """Test PDF processing."""

    def setUp(self):
        """Set up test fixtures."""
        self.processor = PDFProcessor(dpi=150)  # Lower DPI for faster tests
        self.sample_pdf = Path(__file__).parent.parent / "data" / "LISTINO_PREMIUM_2023_web.pdf"

    def test_pdf_not_found(self):
        """Should raise FileNotFoundError for missing PDF."""
        with self.assertRaises(FileNotFoundError):
            self.processor.get_page_count("nonexistent.pdf")

    @unittest.skipUnless(
        (Path(__file__).parent.parent / "data" / "LISTINO_PREMIUM_2023_web.pdf").exists(),
        "Sample PDF not available"
    )
    def test_get_page_count(self):
        """Should return correct page count."""
        count = self.processor.get_page_count(self.sample_pdf)
        self.assertGreater(count, 0)
        print(f"  PDF has {count} pages")

    @unittest.skipUnless(
        (Path(__file__).parent.parent / "data" / "LISTINO_PREMIUM_2023_web.pdf").exists(),
        "Sample PDF not available"
    )
    def test_extract_single_page(self):
        """Should extract a single page as PIL Image."""
        image = self.processor.extract_single_page(self.sample_pdf, 1)
        self.assertIsNotNone(image)
        self.assertGreater(image.width, 0)
        self.assertGreater(image.height, 0)
        print(f"  Page 1 image size: {image.width}x{image.height}")

    @unittest.skipUnless(
        (Path(__file__).parent.parent / "data" / "LISTINO_PREMIUM_2023_web.pdf").exists(),
        "Sample PDF not available"
    )
    def test_extract_all_pages(self):
        """Should extract all pages as images."""
        pages = self.processor.extract_pages_as_images(self.sample_pdf)
        self.assertGreater(len(pages), 0)
        for page_num, image in pages:
            self.assertGreater(page_num, 0)
            self.assertIsNotNone(image)
        print(f"  Extracted {len(pages)} pages")


class TestImageProcessor(unittest.TestCase):
    """Test image processing for Vision API."""

    def setUp(self):
        """Set up test fixtures."""
        from PIL import Image
        self.processor = ImageProcessor(max_dimension=1024)
        # Create a test image
        self.test_image = Image.new("RGB", (2000, 1500), color="white")

    def test_resize_large_image(self):
        """Should resize images exceeding max dimension."""
        resized = self.processor.resize_if_needed(self.test_image)
        self.assertLessEqual(resized.width, 1024)
        self.assertLessEqual(resized.height, 1024)

    def test_no_resize_small_image(self):
        """Should not resize images within limits."""
        from PIL import Image
        small = Image.new("RGB", (500, 400), color="white")
        result = self.processor.resize_if_needed(small)
        self.assertEqual(result.width, 500)
        self.assertEqual(result.height, 400)

    def test_encode_to_base64(self):
        """Should produce valid base64 string."""
        b64 = self.processor.encode_to_base64(self.test_image)
        self.assertIsInstance(b64, str)
        self.assertGreater(len(b64), 0)

    def test_get_data_uri(self):
        """Should produce valid data URI."""
        uri = self.processor.get_data_uri(self.test_image)
        self.assertTrue(uri.startswith("data:image/png;base64,"))

    def test_aspect_ratio_preserved(self):
        """Resize should maintain aspect ratio."""
        from PIL import Image
        wide = Image.new("RGB", (4000, 2000), color="white")
        resized = self.processor.resize_if_needed(wide)
        original_ratio = 4000 / 2000
        new_ratio = resized.width / resized.height
        self.assertAlmostEqual(original_ratio, new_ratio, places=1)


class TestExcelExporter(unittest.TestCase):
    """Test Excel export functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.exporter = ExcelExporter()
        self.output_path = Path(__file__).parent.parent / "outputs" / "test_output.xlsx"

        # Sample products
        self.sample_products = [
            ValidatedProduct(
                product_name="Gas Cooking Range 2 Burners",
                model="LXG9F2PS",
                product_code="Cod. 13717200",
                category="Gas Cooking Range",
                description_en="Gas cooking range with 2 burners on open stand",
                price_eur=1821.0,
                gas_power_kw=16.0,
                net_weight_kg=80.0,
                page_number=1,
                confidence_score=0.95,
            ),
            ValidatedProduct(
                product_name="Gas Cooking Range 2 Burners (Variant)",
                model="LXG9F2PS/SC",
                product_code="Cod. 13717210",
                category="Gas Cooking Range",
                description_en="Version with cupboard",
                price_eur=1950.0,
                gas_power_kw=16.0,
                net_weight_kg=85.0,
                is_variant=True,
                parent_model="LXG9F2PS",
                page_number=1,
                confidence_score=0.92,
            ),
            ValidatedProduct(
                product_name="Stainless steel splashback",
                model="LXG9F2PS (Accessory)",
                product_code="Cod. 13799001",
                category="Accessory",
                description_en="Stainless steel splashback",
                price_eur=120.0,
                is_accessory=True,
                parent_model="LXG9F2PS",
                page_number=1,
                confidence_score=0.90,
            ),
        ]

    def test_export_creates_file(self):
        """Should create an Excel file."""
        result = self.exporter.export(self.sample_products, self.output_path)
        self.assertTrue(result.exists())
        print(f"  Created: {result}")

    def test_export_empty_list(self):
        """Should handle empty product list."""
        result = self.exporter.export([], self.output_path)
        self.assertTrue(result.exists())

    def test_export_content(self):
        """Should contain correct data."""
        import openpyxl

        self.exporter.export(self.sample_products, self.output_path)
        wb = openpyxl.load_workbook(self.output_path)
        ws = wb.active

        # Check header row
        self.assertEqual(ws.cell(row=1, column=1).value, "Product Name")
        self.assertEqual(ws.cell(row=1, column=3).value, "Model")

        # Check data row
        self.assertEqual(ws.cell(row=2, column=1).value, "Gas Cooking Range 2 Burners")
        self.assertEqual(ws.cell(row=2, column=3).value, "LXG9F2PS")

        # Check summary sheet exists
        self.assertIn("Summary", wb.sheetnames)

        wb.close()
        print("  Excel content verified ✓")

    def tearDown(self):
        """Clean up test files."""
        if self.output_path.exists():
            self.output_path.unlink()


class TestIntegration(unittest.TestCase):
    """Integration tests (require OPENAI_API_KEY)."""

    @unittest.skipUnless(
        os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_API_KEY") != "your_openai_api_key_here",
        "OPENAI_API_KEY not set — skipping integration tests"
    )
    def test_full_pipeline_single_page(self):
        """Test full pipeline on a single page."""
        from agents.extractor_agent import ExtractorAgent
        from agents.validator_agent import ValidatorAgent

        settings = get_settings()
        settings.validate()

        pdf_path = settings.default_pdf_path
        if not pdf_path.exists():
            self.skipTest("Sample PDF not available")

        # Extract single page
        processor = PDFProcessor(dpi=200)
        pages = processor.extract_pages_as_images(pdf_path, start_page=0, end_page=1)

        extractor = ExtractorAgent(settings)
        extractions = extractor.extract_pages(pages)

        self.assertEqual(len(extractions), 1)
        self.assertGreater(len(extractions[0].products), 0)

        print(f"  Extracted {len(extractions[0].products)} products from page 1")
        for product in extractions[0].products:
            print(f"    - {product.model}: {product.product_name} ({product.price_eur}€)")


if __name__ == "__main__":
    print("\n🧪 Running AI Catalogue Extraction Agent Tests\n")
    unittest.main(verbosity=2)
