"""Validation Agent for extracted product data quality assurance.

Reviews extracted products for completeness, consistency, and accuracy.
Assigns confidence scores and flags data quality issues.
"""

import time
from typing import List

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from config.settings import Settings
from schemas.product_schema import Product, ValidatedProduct, PageExtraction
from prompts.validation_prompt import (
    VALIDATION_SYSTEM_PROMPT,
    get_validation_user_prompt,
)


class ValidationResult:
    """Container for validation results."""

    def __init__(self, products: List[ValidatedProduct]):
        self.products = products

    @property
    def total_products(self) -> int:
        return len(self.products)

    @property
    def average_confidence(self) -> float:
        if not self.products:
            return 0.0
        return sum(p.confidence_score for p in self.products) / len(self.products)

    @property
    def low_confidence_products(self) -> List[ValidatedProduct]:
        return [p for p in self.products if p.confidence_score < 0.7]


class ValidatorAgent:
    """LangChain-powered agent for validating extracted product data."""

    def __init__(self, settings: Settings):
        """
        Initialize the validation agent.

        Args:
            settings: Application settings with API key and model config.
        """
        self.settings = settings

        self.llm = ChatOpenAI(
            model=settings.MODEL_NAME,
            api_key=settings.OPENAI_API_KEY,
            max_tokens=settings.MAX_TOKENS,
            temperature=settings.TEMPERATURE,
        )

    def _flatten_products(
        self,
        extractions: List[PageExtraction],
    ) -> List[dict]:
        """Flatten hierarchical extractions into a flat product list.

        Converts nested Product objects (with variants and accessories)
        into a flat list of dictionaries for validation.

        Args:
            extractions: List of page extractions.

        Returns:
            List of flattened product dictionaries.
        """
        flat_products = []

        for extraction in extractions:
            for product in extraction.products:
                # Main product
                main_entry = {
                    "product_name": product.product_name,
                    "model": product.model,
                    "product_code": product.product_code,
                    "category": product.category,
                    "description_en": product.description_en,
                    "price_eur": product.price_eur,
                    "gas_power_kw": product.specifications.gas_power_kw,
                    "heat_output_kcal": product.specifications.heat_output_kcal,
                    "electric_power_kw": product.specifications.electric_power_kw,
                    "voltage": product.specifications.voltage,
                    "net_weight_kg": product.specifications.net_weight_kg,
                    "gross_weight_kg": product.specifications.gross_weight_kg,
                    "package_dimensions_cm": product.specifications.package_dimensions_cm,
                    "is_variant": False,
                    "parent_model": None,
                    "is_accessory": False,
                    "page_number": extraction.page_number,
                }
                flat_products.append(main_entry)

                # Variants
                for variant in product.variants:
                    variant_entry = {
                        "product_name": f"{product.product_name} (Variant)",
                        "model": variant.model,
                        "product_code": variant.product_code,
                        "category": product.category,
                        "description_en": variant.description,
                        "price_eur": variant.price_eur,
                        "gas_power_kw": product.specifications.gas_power_kw,
                        "heat_output_kcal": product.specifications.heat_output_kcal,
                        "electric_power_kw": product.specifications.electric_power_kw,
                        "voltage": product.specifications.voltage,
                        "net_weight_kg": product.specifications.net_weight_kg,
                        "gross_weight_kg": product.specifications.gross_weight_kg,
                        "package_dimensions_cm": product.specifications.package_dimensions_cm,
                        "is_variant": True,
                        "parent_model": product.model,
                        "is_accessory": False,
                        "page_number": extraction.page_number,
                    }
                    flat_products.append(variant_entry)

                # Accessories
                for accessory in product.optional_accessories:
                    acc_entry = {
                        "product_name": accessory.name,
                        "model": f"{product.model} (Accessory)",
                        "product_code": accessory.code or "",
                        "category": "Accessory",
                        "description_en": accessory.name,
                        "price_eur": accessory.price_eur,
                        "gas_power_kw": None,
                        "heat_output_kcal": None,
                        "electric_power_kw": None,
                        "voltage": None,
                        "net_weight_kg": None,
                        "gross_weight_kg": None,
                        "package_dimensions_cm": None,
                        "is_variant": False,
                        "parent_model": product.model,
                        "is_accessory": True,
                        "page_number": extraction.page_number,
                    }
                    flat_products.append(acc_entry)

        return flat_products

    def validate(
        self,
        extractions: List[PageExtraction],
    ) -> ValidationResult:
        """Validate all extracted products using the GPT validation agent.

        Splits products into batches to avoid exceeding token limits,
        then merges results.

        Args:
            extractions: List of page extractions to validate.

        Returns:
            ValidationResult with validated and scored products.
        """
        # Flatten hierarchical data
        flat_products = self._flatten_products(extractions)

        if not flat_products:
            print("  ⚠ No products to validate.")
            return ValidationResult(products=[])

        batch_size = self.settings.VALIDATION_BATCH_SIZE
        total = len(flat_products)
        print(f"  Validating {total} items (batch size: {batch_size})...")

        # Split into batches
        batches = [
            flat_products[i:i + batch_size]
            for i in range(0, total, batch_size)
        ]

        all_validated: List[ValidatedProduct] = []

        for batch_idx, batch in enumerate(batches, 1):
            print(f"    Batch {batch_idx}/{len(batches)} ({len(batch)} items)...", end=" ")

            result = self._validate_batch(batch)
            all_validated.extend(result)
            print(f"✓")

        avg_conf = sum(p.confidence_score for p in all_validated) / max(len(all_validated), 1)
        print(
            f"  ✓ Validated {len(all_validated)} products "
            f"(avg confidence: {avg_conf:.2f})"
        )

        return ValidationResult(products=all_validated)

    def _validate_batch(
        self,
        batch: List[dict],
    ) -> List[ValidatedProduct]:
        """Validate a single batch of products via GPT.

        Falls back to rule-based validation on failure.

        Args:
            batch: List of flattened product dictionaries.

        Returns:
            List of ValidatedProduct instances.
        """
        from pydantic import BaseModel, Field

        class ValidationResponse(BaseModel):
            """Response from the validation agent."""
            validated_products: List[ValidatedProduct] = Field(
                description="List of validated products with confidence scores."
            )

        # Build validation messages
        messages = [
            SystemMessage(content=VALIDATION_SYSTEM_PROMPT),
            HumanMessage(content=get_validation_user_prompt(batch)),
        ]

        structured_llm = self.llm.with_structured_output(ValidationResponse)

        try:
            result = structured_llm.invoke(messages)
            return result.validated_products

        except Exception as e:
            print(f"\n    ⚠ Batch validation failed: {e}")
            print("    → Falling back to rule-based validation for this batch...")
            result = self._rule_based_validation(batch)
            return result.products

    def _rule_based_validation(
        self,
        flat_products: List[dict],
    ) -> ValidationResult:
        """Fallback rule-based validation when API call fails.

        Applies basic validation rules without LLM.

        Args:
            flat_products: List of flattened product dictionaries.

        Returns:
            ValidationResult with basic confidence scores.
        """
        validated = []

        for product_data in flat_products:
            confidence = 1.0
            notes = []

            # Check required fields
            if not product_data.get("product_name"):
                confidence -= 0.3
                notes.append("Missing product name")

            if not product_data.get("model"):
                confidence -= 0.3
                notes.append("Missing model")

            if not product_data.get("product_code"):
                confidence -= 0.2
                notes.append("Missing product code")

            # Check price
            price = product_data.get("price_eur")
            if price is not None:
                if price <= 0:
                    confidence -= 0.2
                    notes.append("Invalid price (non-positive)")
                elif price > 50000:
                    confidence -= 0.1
                    notes.append("Unusually high price")
            elif not product_data.get("is_accessory"):
                confidence -= 0.1
                notes.append("Missing price")

            # Check specs consistency for main products
            if not product_data.get("is_variant") and not product_data.get("is_accessory"):
                if product_data.get("gas_power_kw") is None and product_data.get("electric_power_kw") is None:
                    confidence -= 0.1
                    notes.append("Missing power specifications")

            confidence = max(0.0, confidence)

            validated_product = ValidatedProduct(
                product_name=product_data.get("product_name", "Unknown"),
                model=product_data.get("model", "Unknown"),
                product_code=product_data.get("product_code", ""),
                category=product_data.get("category", "Unknown"),
                description_en=product_data.get("description_en"),
                price_eur=product_data.get("price_eur"),
                gas_power_kw=product_data.get("gas_power_kw"),
                heat_output_kcal=product_data.get("heat_output_kcal"),
                electric_power_kw=product_data.get("electric_power_kw"),
                voltage=product_data.get("voltage"),
                net_weight_kg=product_data.get("net_weight_kg"),
                gross_weight_kg=product_data.get("gross_weight_kg"),
                package_dimensions_cm=product_data.get("package_dimensions_cm"),
                is_variant=product_data.get("is_variant", False),
                parent_model=product_data.get("parent_model"),
                is_accessory=product_data.get("is_accessory", False),
                page_number=product_data.get("page_number", 0),
                confidence_score=round(confidence, 2),
                validation_notes="; ".join(notes) if notes else None,
            )
            validated.append(validated_product)

        avg_conf = sum(p.confidence_score for p in validated) / max(len(validated), 1)
        print(
            f"  ✓ Rule-based validation: {len(validated)} products "
            f"(avg confidence: {avg_conf:.2f})"
        )

        return ValidationResult(products=validated)
