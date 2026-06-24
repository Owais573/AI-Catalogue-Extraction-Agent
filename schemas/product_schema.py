"""Pydantic models for structured product data extraction.

These schemas define the exact structure that GPT Vision must return,
enabling LangChain's structured output to parse responses reliably.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class TechnicalSpecs(BaseModel):
    """Technical specifications extracted from the grey spec boxes."""

    gas_power_kw: Optional[float] = Field(
        default=None,
        description="Gas power in kilowatts (kW). Found near the flame icon."
    )
    heat_output_kcal: Optional[float] = Field(
        default=None,
        description="Heat output in kcal/h."
    )
    heat_output_btu: Optional[float] = Field(
        default=None,
        description="Heat output in Btu/h."
    )
    electric_power_kw: Optional[float] = Field(
        default=None,
        description="Electric power in kW. Only present for electric/combined models."
    )
    voltage: Optional[str] = Field(
        default=None,
        description="Voltage specification (e.g., '400V 3N~', '230V 1N~')."
    )
    net_weight_kg: Optional[float] = Field(
        default=None,
        description="Net weight of the product in kilograms."
    )
    gross_weight_kg: Optional[float] = Field(
        default=None,
        description="Gross weight including packaging in kilograms."
    )
    package_dimensions_cm: Optional[str] = Field(
        default=None,
        description="Package dimensions in cm format 'LxWxH'."
    )
    package_volume_m3: Optional[float] = Field(
        default=None,
        description="Package volume in cubic meters."
    )


class ProductVariant(BaseModel):
    """A variant of a main product (e.g., /SC version)."""

    model: str = Field(
        description="Variant model name (e.g., 'LXG9F2PS/SC')."
    )
    product_code: str = Field(
        description="Variant product code (e.g., 'Cod. 13717210')."
    )
    price_eur: Optional[float] = Field(
        default=None,
        description="Price in EUR. Parse European format: '1.821' = 1821."
    )
    description: Optional[str] = Field(
        default=None,
        description="Short description of the variant difference."
    )


class OptionalAccessory(BaseModel):
    """An optional accessory listed under a product."""

    name: str = Field(
        description="Name/description of the accessory."
    )
    code: Optional[str] = Field(
        default=None,
        description="Product code for the accessory."
    )
    price_eur: Optional[float] = Field(
        default=None,
        description="Price in EUR for the accessory."
    )


class Product(BaseModel):
    """A single product extracted from a catalogue page."""

    product_name: str = Field(
        description="Full product name/title as shown in the catalogue."
    )
    model: str = Field(
        description="Model number/code (e.g., 'LXG9F2PS')."
    )
    product_code: str = Field(
        description="Product catalogue code (e.g., 'Cod. 13717200')."
    )
    category: str = Field(
        description="Product category (e.g., 'Gas Cooking Range', 'Oven', 'Combined Unit')."
    )
    description_it: Optional[str] = Field(
        default=None,
        description="Product description in Italian."
    )
    description_en: Optional[str] = Field(
        default=None,
        description="Product description in English."
    )
    price_eur: Optional[float] = Field(
        default=None,
        description="List price in EUR. Parse European format: '1.821' = 1821."
    )
    specifications: TechnicalSpecs = Field(
        default_factory=TechnicalSpecs,
        description="Technical specifications from the grey spec boxes."
    )
    variants: List[ProductVariant] = Field(
        default_factory=list,
        description="List of product variants (e.g., /SC versions)."
    )
    optional_accessories: List[OptionalAccessory] = Field(
        default_factory=list,
        description="List of optional accessories with prices."
    )
    burner_configuration: Optional[str] = Field(
        default=None,
        description="Burner layout description (e.g., '2x 10kW + 2x 6kW')."
    )


class PageExtraction(BaseModel):
    """Extraction result for a single catalogue page."""

    page_number: int = Field(
        description="The page number in the PDF (1-indexed)."
    )
    products: List[Product] = Field(
        default_factory=list,
        description="List of all products found on this page."
    )


class ValidatedProduct(BaseModel):
    """A product that has been validated by the validation agent."""

    product_name: str = Field(description="Full product name.")
    model: str = Field(description="Model number.")
    product_code: str = Field(description="Product code.")
    category: str = Field(description="Product category.")
    description_en: Optional[str] = Field(default=None, description="English description.")
    price_eur: Optional[float] = Field(default=None, description="Price in EUR.")

    # Flattened specs
    gas_power_kw: Optional[float] = Field(default=None)
    heat_output_kcal: Optional[float] = Field(default=None)
    electric_power_kw: Optional[float] = Field(default=None)
    voltage: Optional[str] = Field(default=None)
    net_weight_kg: Optional[float] = Field(default=None)
    gross_weight_kg: Optional[float] = Field(default=None)
    package_dimensions_cm: Optional[str] = Field(default=None)

    # Variant info (if this row represents a variant)
    is_variant: bool = Field(default=False, description="True if this is a variant row.")
    parent_model: Optional[str] = Field(default=None, description="Parent model if variant.")

    # Accessory info (if this row represents an accessory)
    is_accessory: bool = Field(default=False, description="True if this is an accessory row.")

    # Metadata
    page_number: int = Field(description="Source page number.")
    confidence_score: float = Field(
        default=1.0,
        description="Confidence score from validation (0.0 to 1.0)."
    )
    validation_notes: Optional[str] = Field(
        default=None,
        description="Notes from the validation agent about data quality."
    )
