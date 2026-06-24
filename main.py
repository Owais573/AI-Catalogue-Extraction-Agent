"""AI Catalogue Extraction Agent — Main Entry Point.

Orchestrates the full PDF → Extract → Validate → Excel pipeline.

Usage:
    python main.py                              # Process default PDF
    python main.py --pdf data/catalogue.pdf     # Process specific PDF
    python main.py --pages 1-4                  # Process page range
    python main.py --skip-validation            # Skip validation step
"""

import argparse
import sys
import time
from pathlib import Path

from config.settings import get_settings
from utils.pdf_processor import PDFProcessor
from utils.image_processor import ImageProcessor
from agents.extractor_agent import ExtractorAgent
from agents.validator_agent import ValidatorAgent
from services.excel_exporter import ExcelExporter


def print_banner():
    """Print the application banner."""
    print()
    print("=" * 56)
    print("  🤖 AI Catalogue Extraction Agent")
    print("  Powered by LangChain + GPT-4o Vision")
    print("=" * 56)
    print()


def print_summary(total_pages, total_products, total_variants, total_accessories, avg_confidence, output_path, elapsed):
    """Print the extraction summary."""
    print()
    print("─" * 56)
    print("  📊 Extraction Summary")
    print("─" * 56)
    print(f"  Pages Processed:    {total_pages}")
    print(f"  Main Products:      {total_products}")
    print(f"  Variants:           {total_variants}")
    print(f"  Accessories:        {total_accessories}")
    print(f"  Total Items:        {total_products + total_variants + total_accessories}")
    print(f"  Avg Confidence:     {avg_confidence:.1%}")
    print(f"  Time Elapsed:       {elapsed:.1f}s")
    print(f"  Output:             {output_path}")
    print("─" * 56)
    print()
    print("  ✅ Done!")
    print()


def parse_page_range(page_range_str: str) -> tuple[int, int]:
    """Parse a page range string like '1-4' or '2'.

    Args:
        page_range_str: Page range string.

    Returns:
        Tuple of (start_page, end_page) as 0-indexed values
        suitable for PDFProcessor.
    """
    if "-" in page_range_str:
        parts = page_range_str.split("-")
        start = int(parts[0]) - 1  # Convert to 0-indexed
        end = int(parts[1])        # end_page is exclusive
        return start, end
    else:
        page = int(page_range_str)
        return page - 1, page


def main():
    """Run the full extraction pipeline."""

    # ── Parse arguments ───────────────────────────────────
    parser = argparse.ArgumentParser(
        description="AI Catalogue Extraction Agent"
    )
    parser.add_argument(
        "--pdf",
        type=str,
        default=None,
        help="Path to the PDF catalogue file.",
    )
    parser.add_argument(
        "--pages",
        type=str,
        default=None,
        help="Page range to process (e.g., '1-4' or '2'). Default: all pages.",
    )
    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Skip the validation agent step.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output Excel file path.",
    )

    args = parser.parse_args()

    # ── Initialize ────────────────────────────────────────
    print_banner()
    start_time = time.time()

    settings = get_settings()

    try:
        settings.validate()
    except (ValueError, FileNotFoundError) as e:
        print(f"  ❌ Configuration Error: {e}")
        sys.exit(1)

    settings.ensure_output_dir()

    # Determine PDF path
    pdf_path = Path(args.pdf) if args.pdf else settings.default_pdf_path
    if not pdf_path.exists():
        print(f"  ❌ PDF not found: {pdf_path}")
        sys.exit(1)

    # Determine output path
    output_path = (
        Path(args.output) if args.output
        else settings.OUTPUT_DIR / "extracted_products.xlsx"
    )

    # ── Step 1: Load PDF ──────────────────────────────────
    print(f"  📄 Processing: {pdf_path.name}")

    pdf_processor = PDFProcessor(dpi=settings.PDF_DPI)
    total_pages = pdf_processor.get_page_count(pdf_path)
    print(f"     Total Pages: {total_pages}")

    # Determine page range
    if args.pages:
        start_page, end_page = parse_page_range(args.pages)
        print(f"     Processing:  pages {start_page + 1} to {end_page}")
    else:
        start_page, end_page = 0, None
        print(f"     Processing:  all pages")

    # Convert pages to images
    print("\n  📸 Converting pages to images...")
    pages = pdf_processor.extract_pages_as_images(
        pdf_path,
        start_page=start_page,
        end_page=end_page,
    )
    print(f"     ✓ Converted {len(pages)} pages to high-res images")

    # ── Step 2: Extract Products ──────────────────────────
    print("\n  🤖 Running Extraction Agent...")

    extractor = ExtractorAgent(settings)
    extractions = extractor.extract_pages(pages)

    total_products_extracted = sum(
        len(ext.products) for ext in extractions
    )
    print(f"\n     ✓ Total products extracted: {total_products_extracted}")

    # ── Step 3: Validate ──────────────────────────────────
    if not args.skip_validation:
        print("\n  🧠 Running Validation Agent...")
        validator = ValidatorAgent(settings)
        validation_result = validator.validate(extractions)
        validated_products = validation_result.products
    else:
        print("\n  ⏭ Skipping validation (--skip-validation)")
        # Direct flattening without validation
        validator = ValidatorAgent(settings)
        flat_products = validator._flatten_products(extractions)
        from schemas.product_schema import ValidatedProduct
        validated_products = [
            ValidatedProduct(
                **{k: v for k, v in p.items()},
                confidence_score=1.0,
                validation_notes=None,
            )
            for p in flat_products
        ]

    # ── Step 4: Export to Excel ───────────────────────────
    print("\n  📊 Exporting to Excel...")

    exporter = ExcelExporter()
    result_path = exporter.export(validated_products, output_path)

    # ── Summary ───────────────────────────────────────────
    elapsed = time.time() - start_time

    main_count = sum(1 for p in validated_products if not p.is_variant and not p.is_accessory)
    variant_count = sum(1 for p in validated_products if p.is_variant)
    accessory_count = sum(1 for p in validated_products if p.is_accessory)
    avg_confidence = (
        sum(p.confidence_score for p in validated_products) / max(len(validated_products), 1)
    )

    print_summary(
        total_pages=len(pages),
        total_products=main_count,
        total_variants=variant_count,
        total_accessories=accessory_count,
        avg_confidence=avg_confidence,
        output_path=result_path,
        elapsed=elapsed,
    )


if __name__ == "__main__":
    main()
