"""Application settings and configuration."""

import os
from pathlib import Path
from dotenv import load_dotenv


# Load environment variables from .env file
load_dotenv()

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    """Central configuration for the AI Catalogue Extraction Agent."""

    # ── OpenAI ────────────────────────────────────────────────
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    MODEL_NAME: str = "gpt-4o"
    MAX_TOKENS: int = 16384
    TEMPERATURE: float = 0.0  # Deterministic extraction

    # ── PDF Processing ────────────────────────────────────────
    PDF_DPI: int = 300  # High-res page rendering
    IMAGE_FORMAT: str = "png"
    MAX_IMAGE_DIMENSION: int = 2048  # Max dimension for Vision API

    # ── Paths ─────────────────────────────────────────────────
    DATA_DIR: Path = BASE_DIR / "data"
    OUTPUT_DIR: Path = BASE_DIR / "outputs"
    DEFAULT_PDF: str = "LISTINO_PREMIUM_2023_web.pdf"

    # ── Processing ────────────────────────────────────────────
    BATCH_SIZE: int = 1  # Pages per API call (1 = sequential)
    VALIDATION_BATCH_SIZE: int = 15  # Products per validation API call
    RETRY_ATTEMPTS: int = 3
    RETRY_DELAY: float = 2.0  # Seconds between retries

    def validate(self) -> None:
        """Validate that required settings are configured."""
        if not self.OPENAI_API_KEY or self.OPENAI_API_KEY == "your_openai_api_key_here":
            raise ValueError(
                "OPENAI_API_KEY is not set. "
                "Please set it in your .env file."
            )

        if not self.DATA_DIR.exists():
            raise FileNotFoundError(
                f"Data directory not found: {self.DATA_DIR}"
            )

    @property
    def default_pdf_path(self) -> Path:
        """Full path to the default PDF catalogue."""
        return self.DATA_DIR / self.DEFAULT_PDF

    def ensure_output_dir(self) -> None:
        """Create output directory if it doesn't exist."""
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ── Singleton accessor ────────────────────────────────────────
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get or create the singleton Settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
