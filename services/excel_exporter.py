"""Excel export service for validated product data.

Generates formatted .xlsx files from validated product data
with styled headers, auto-sized columns, and conditional formatting.
"""

from pathlib import Path
from typing import List

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from schemas.product_schema import ValidatedProduct


class ExcelExporter:
    """Exports validated product data to formatted Excel files."""

    # Column configuration: (header_name, field_name, width)
    COLUMNS = [
        ("Product Name", "product_name", 35),
        ("Category", "category", 20),
        ("Model", "model", 20),
        ("Product Code", "product_code", 18),
        ("Description (EN)", "description_en", 40),
        ("Price (EUR)", "price_eur", 14),
        ("Gas Power (kW)", "gas_power_kw", 15),
        ("Heat Output (kcal/h)", "heat_output_kcal", 20),
        ("Electric Power (kW)", "electric_power_kw", 18),
        ("Voltage", "voltage", 14),
        ("Net Weight (kg)", "net_weight_kg", 16),
        ("Gross Weight (kg)", "gross_weight_kg", 16),
        ("Package Dimensions (cm)", "package_dimensions_cm", 25),
        ("Type", "row_type", 12),
        ("Parent Model", "parent_model", 18),
        ("Page Number", "page_number", 13),
        ("Confidence", "confidence_score", 12),
        ("Validation Notes", "validation_notes", 35),
    ]

    # Styles
    HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    HEADER_FILL = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
    HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)

    DATA_FONT = Font(name="Calibri", size=10)
    DATA_ALIGNMENT = Alignment(vertical="center", wrap_text=True)

    VARIANT_FILL = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    ACCESSORY_FILL = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    LOW_CONFIDENCE_FILL = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")

    THIN_BORDER = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )

    def _get_row_type(self, product: ValidatedProduct) -> str:
        """Determine the display row type for a product."""
        if product.is_accessory:
            return "Accessory"
        elif product.is_variant:
            return "Variant"
        return "Main"

    def export(
        self,
        products: List[ValidatedProduct],
        output_path: str | Path,
    ) -> Path:
        """Export validated products to a formatted Excel file.

        Args:
            products: List of validated products to export.
            output_path: Path for the output .xlsx file.

        Returns:
            Path to the created Excel file.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        wb = Workbook()
        ws = wb.active
        ws.title = "Extracted Products"

        # ── Write headers ─────────────────────────────────────
        for col_idx, (header, _, width) in enumerate(self.COLUMNS, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL
            cell.alignment = self.HEADER_ALIGNMENT
            cell.border = self.THIN_BORDER
            ws.column_dimensions[get_column_letter(col_idx)].width = width

        # Set header row height
        ws.row_dimensions[1].height = 30

        # ── Write data rows ───────────────────────────────────
        for row_idx, product in enumerate(products, 2):
            row_type = self._get_row_type(product)

            for col_idx, (_, field_name, _) in enumerate(self.COLUMNS, 1):
                if field_name == "row_type":
                    value = row_type
                else:
                    value = getattr(product, field_name, None)

                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.font = self.DATA_FONT
                cell.alignment = self.DATA_ALIGNMENT
                cell.border = self.THIN_BORDER

                # Apply row-level highlighting
                if product.is_variant:
                    cell.fill = self.VARIANT_FILL
                elif product.is_accessory:
                    cell.fill = self.ACCESSORY_FILL
                elif product.confidence_score < 0.7:
                    cell.fill = self.LOW_CONFIDENCE_FILL

            # Format price column with Euro formatting
            price_col = next(
                (i for i, (_, f, _) in enumerate(self.COLUMNS, 1) if f == "price_eur"),
                None,
            )
            if price_col:
                price_cell = ws.cell(row=row_idx, column=price_col)
                if price_cell.value is not None:
                    price_cell.number_format = '#,##0.00 €'

            # Format confidence as percentage
            conf_col = next(
                (i for i, (_, f, _) in enumerate(self.COLUMNS, 1) if f == "confidence_score"),
                None,
            )
            if conf_col:
                conf_cell = ws.cell(row=row_idx, column=conf_col)
                if conf_cell.value is not None:
                    conf_cell.number_format = '0%'

        # ── Add auto-filter ───────────────────────────────────
        if products:
            last_col = get_column_letter(len(self.COLUMNS))
            ws.auto_filter.ref = f"A1:{last_col}{len(products) + 1}"

        # ── Freeze header row ─────────────────────────────────
        ws.freeze_panes = "A2"

        # ── Add summary sheet ─────────────────────────────────
        self._add_summary_sheet(wb, products)

        # Save
        wb.save(str(output_path))
        return output_path

    def _add_summary_sheet(
        self,
        wb: Workbook,
        products: List[ValidatedProduct],
    ) -> None:
        """Add a summary statistics sheet to the workbook.

        Args:
            wb: The workbook to add the sheet to.
            products: List of validated products for statistics.
        """
        ws = wb.create_sheet(title="Summary")

        # Header style
        title_font = Font(name="Calibri", bold=True, size=14, color="2F5496")
        label_font = Font(name="Calibri", bold=True, size=11)
        value_font = Font(name="Calibri", size=11)

        # Title
        ws.merge_cells("A1:C1")
        title_cell = ws.cell(row=1, column=1, value="📊 Extraction Summary")
        title_cell.font = title_font

        # Statistics
        main_products = [p for p in products if not p.is_variant and not p.is_accessory]
        variants = [p for p in products if p.is_variant]
        accessories = [p for p in products if p.is_accessory]
        avg_confidence = sum(p.confidence_score for p in products) / max(len(products), 1)

        stats = [
            ("Total Items", len(products)),
            ("Main Products", len(main_products)),
            ("Variants", len(variants)),
            ("Accessories", len(accessories)),
            ("", ""),
            ("Average Confidence", f"{avg_confidence:.1%}"),
            ("High Confidence (≥0.8)", sum(1 for p in products if p.confidence_score >= 0.8)),
            ("Low Confidence (<0.7)", sum(1 for p in products if p.confidence_score < 0.7)),
            ("", ""),
            ("Categories", ""),
        ]

        # Category breakdown
        categories = {}
        for p in main_products:
            categories[p.category] = categories.get(p.category, 0) + 1

        for row_idx, (label, value) in enumerate(stats, 3):
            ws.cell(row=row_idx, column=1, value=label).font = label_font
            ws.cell(row=row_idx, column=2, value=value).font = value_font

        # Category rows
        cat_start = len(stats) + 3
        for idx, (cat, count) in enumerate(sorted(categories.items())):
            ws.cell(row=cat_start + idx, column=1, value=f"  {cat}").font = value_font
            ws.cell(row=cat_start + idx, column=2, value=count).font = value_font

        # Column widths
        ws.column_dimensions["A"].width = 25
        ws.column_dimensions["B"].width = 20
