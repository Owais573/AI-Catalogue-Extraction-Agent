"""Prompt templates module."""

from prompts.extraction_prompt import (
    EXTRACTION_SYSTEM_PROMPT,
    get_extraction_user_prompt,
)
from prompts.validation_prompt import (
    VALIDATION_SYSTEM_PROMPT,
    get_validation_user_prompt,
)

__all__ = [
    "EXTRACTION_SYSTEM_PROMPT",
    "get_extraction_user_prompt",
    "VALIDATION_SYSTEM_PROMPT",
    "get_validation_user_prompt",
]
