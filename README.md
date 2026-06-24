# 🤖 AI Catalogue Extraction Agent

AI-powered PDF catalogue extraction pipeline that converts complex product catalogues, price lists, and specification documents into structured Excel datasets using **LangChain Agents** and **GPT-4o Vision**.

Built with:

- **LangChain** — Agent orchestration and structured output parsing
- **GPT-4o Vision** — Multimodal page image analysis
- **Pydantic** — Typed schemas for extraction validation
- **PyMuPDF** — High-resolution PDF page rendering
- **OpenPyXL** — Formatted Excel export with styling

---

## 📊 Demo Results

Tested on a 4-page professional cooking equipment catalogue (Berto's Chef Solutions S900 series):

| Metric | Result |
|--------|--------|
| Pages Processed | 4 |
| Main Products Extracted | 20 |
| Variants Extracted | 18 |
| Accessories Extracted | 15 |
| **Total Items** | **53** |
| Average Confidence | **84.0%** |
| Processing Time | ~109 seconds |
| API Cost | ~$0.15–$0.30 |

---

## 🚀 Problem Statement

Businesses manage product information inside large PDF catalogues (200–300+ pages) containing:

- Product images and technical drawings
- Pricing tables with regional formats
- Technical specifications behind icons
- Model numbers, SKUs, and product codes
- Variant products and optional accessories
- Multiple languages per description
- Complex multi-column page layouts

Manual extraction takes hours and introduces errors. This system automates the entire process using AI vision models that can "read" the page holistically — including icons, drawings, tables, and conditional layout elements that traditional OCR cannot handle.

---

## 🧠 AI Pipeline Architecture

```text
             PDF Catalogue (200+ pages)
                       │
                       ▼
            ┌─────────────────────┐
            │  PyMuPDF Processor   │  Convert pages → 300 DPI images
            └─────────────────────┘
                       │
                       ▼
            ┌─────────────────────┐
            │  Image Processor     │  Resize + Base64 encode
            └─────────────────────┘
                       │
                       ▼
            ┌─────────────────────┐
            │  Extraction Agent    │  LangChain + GPT-4o Vision
            │                     │  Structured Output (Pydantic)
            └─────────────────────┘
                       │
                       ▼
            ┌─────────────────────┐
            │  Validation Agent    │  Quality checks + confidence scoring
            │                     │  (GPT + rule-based fallback)
            └─────────────────────┘
                       │
                       ▼
            ┌─────────────────────┐
            │  Excel Exporter      │  Formatted .xlsx with styling
            └─────────────────────┘
                       │
                       ▼
          outputs/extracted_products.xlsx
```

---

## ✨ Features

### 📄 PDF Processing

- Renders PDF pages as high-resolution images (300 DPI)
- Handles complex multi-column layouts
- Supports scanned documents and mixed media
- Processes pages sequentially with progress tracking

### 🤖 Extraction Agent

LangChain-powered AI agent with GPT-4o Vision extracts structured product data from each page image:

```json
{
  "product_name": "Gas cooking range with 2 burners on open stand",
  "model": "LXG9F2PS",
  "product_code": "Cod. 13717200",
  "category": "Gas Cooking Range",
  "price_eur": 1821.0,
  "description_en": "Gas cooking range with 2 burners on open stand",
  "specifications": {
    "gas_power_kw": 16.0,
    "heat_output_kcal": 13760.0,
    "net_weight_kg": 80.0,
    "gross_weight_kg": 95.0,
    "package_dimensions_cm": "100x90x95"
  },
  "variants": [
    {
      "model": "LXG9F2PS/SC",
      "product_code": "Cod. 13717210",
      "price_eur": 1950.0
    }
  ],
  "optional_accessories": [
    {
      "name": "Stainless steel splashback",
      "code": "Cod. 13799001",
      "price_eur": 120.0
    }
  ]
}
```

### 🧠 Validation Agent

Second AI agent validates extracted data in **batches** (15 items per API call) to avoid token limits. Falls back to rule-based validation per batch on failure:

- **Completeness** — Required fields present (model, code, price)
- **Price Sanity** — Valid ranges for professional equipment (100€–50,000€)
- **Duplicate Detection** — No duplicate model + code combinations
- **Specification Consistency** — Gas products have gas specs, electric products have voltage
- **Confidence Scoring** — 0.0 to 1.0 per product based on data quality
- **Batch Processing** — Splits large item sets into batches of 15 for reliable validation

### 📊 Excel Export

Generates a formatted Excel file with:

| Column | Description |
|--------|-------------|
| Product Name | Full product name from catalogue |
| Category | Auto-classified (Gas Cooking Range, Oven, etc.) |
| Model | Model number (e.g., LXG9F2PS) |
| Product Code | Catalogue code (e.g., Cod. 13717200) |
| Description (EN) | English product description |
| Price (EUR) | List price in euros |
| Gas Power (kW) | Gas power specification |
| Heat Output (kcal/h) | Heat output specification |
| Electric Power (kW) | Electric power (if applicable) |
| Voltage | Voltage specification |
| Net Weight (kg) | Product net weight |
| Gross Weight (kg) | Gross weight with packaging |
| Package Dimensions (cm) | Package dimensions |
| Type | Main / Variant / Accessory |
| Parent Model | Parent product reference (for variants) |
| Page Number | Source page in PDF |
| Confidence | Validation confidence score |
| Validation Notes | Quality issues flagged |

**Excel styling includes:**

- 🔵 Bold headers with dark blue background
- 🟢 Green rows for variants
- 🟠 Orange rows for accessories
- 🟡 Yellow highlighting for low-confidence items
- Auto-filters and frozen header row
- Summary statistics sheet

---

## 🛠 Tech Stack

### AI & LLM

| Technology | Purpose |
|-----------|---------|
| OpenAI GPT-4o Vision | Multimodal page image analysis |
| LangChain | Agent orchestration and chaining |
| LangChain Structured Output | Guaranteed Pydantic schema compliance |
| Pydantic | Typed data schemas with validation |
| Prompt Engineering | Catalogue-specific extraction prompts |

### Backend

| Technology | Purpose |
|-----------|---------|
| Python 3.12+ | Core runtime |
| PyMuPDF (fitz) | PDF rendering at 300 DPI |
| Pillow | Image processing and encoding |
| python-dotenv | Environment variable management |

### Data Processing

| Technology | Purpose |
|-----------|---------|
| Pandas | Data manipulation |
| OpenPyXL | Excel file generation with formatting |

---

## 📂 Project Structure

```text
AI-Catalogue-Extraction-Agent/
│
├── agents/
│   ├── __init__.py
│   ├── extractor_agent.py         # LangChain + GPT-4o Vision extraction
│   └── validator_agent.py         # Data quality validation + scoring
│
├── schemas/
│   ├── __init__.py
│   └── product_schema.py          # 6 Pydantic models (hierarchical)
│
├── services/
│   ├── __init__.py
│   └── excel_exporter.py          # Formatted Excel export with styling
│
├── utils/
│   ├── __init__.py
│   ├── pdf_processor.py           # PyMuPDF page-to-image conversion
│   └── image_processor.py         # Base64 encoding for Vision API
│
├── prompts/
│   ├── __init__.py
│   ├── extraction_prompt.py       # Detailed vision extraction prompts
│   └── validation_prompt.py       # Validation + confidence scoring prompts
│
├── config/
│   ├── __init__.py
│   └── settings.py                # Central configuration with .env loading
│
├── data/
│   └── LISTINO_PREMIUM_2023_web.pdf
│
├── outputs/
│   └── extracted_products.xlsx    # Generated output
│
├── tests/
│   ├── __init__.py
│   └── test_extraction.py         # 23 unit + integration tests
│
├── main.py                        # CLI entry point
├── requirements.txt               # Python dependencies
├── .env                           # API keys (not committed)
├── .env.example                   # Environment template
├── .gitignore
└── README.md
```

---

## ⚙️ Installation

### Prerequisites

- Python 3.12+
- OpenAI API key with GPT-4o access

### Setup

Clone the project:

```bash
git clone <repo-url>
cd AI-Catalogue-Extraction-Agent
```

Create virtual environment and install dependencies:

```bash
python -m venv venv
```

Activate the environment:

```bash
# Windows
.\venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## 🔐 Environment Setup

Copy the example environment file:

```bash
cp .env.example .env
```

Add your OpenAI API key:

```env
OPENAI_API_KEY=sk-your-actual-api-key-here
```

---

## ▶️ Usage

### Basic Usage

Place your PDF catalogue in the `data/` directory, then run:

```bash
python main.py
```

### CLI Options

```bash
# Process a specific PDF
python main.py --pdf data/other_catalogue.pdf

# Process specific pages only
python main.py --pages 1-2

# Skip validation step (faster)
python main.py --skip-validation

# Custom output path
python main.py --output outputs/custom_output.xlsx

# Combine options
python main.py --pdf data/catalogue.pdf --pages 1-4 --output outputs/result.xlsx
```

### Example Output

```text
========================================================
  🤖 AI Catalogue Extraction Agent
  Powered by LangChain + GPT-4o Vision
========================================================

  📄 Processing: LISTINO_PREMIUM_2023_web.pdf
     Total Pages: 4
     Processing:  all pages

  📸 Converting pages to images...
     ✓ Converted 4 pages to high-res images

  🤖 Running Extraction Agent...

  Processing page 1...
  ✓ Extractor Agent: Found 5 products

  Processing page 2...
  ✓ Extractor Agent: Found 5 products

  Processing page 3...
  ✓ Extractor Agent: Found 5 products

  Processing page 4...
  ✓ Extractor Agent: Found 5 products

     ✓ Total products extracted: 20

  🧠 Running Validation Agent...
  Validating 53 items (batch size: 15)...
    Batch 1/4 (15 items)... ✓
    Batch 2/4 (15 items)... ✓
    Batch 3/4 (15 items)... ✓
    Batch 4/4 (8 items)... ✓
  ✓ Validated 53 products (avg confidence: 0.84)

  📊 Exporting to Excel...

────────────────────────────────────────────────────────
  📊 Extraction Summary
────────────────────────────────────────────────────────
  Pages Processed:    4
  Main Products:      20
  Variants:           18
  Accessories:        15
  Total Items:        53
  Avg Confidence:     84.0%
  Time Elapsed:       108.7s
  Output:             outputs/extracted_products.xlsx
────────────────────────────────────────────────────────

  ✅ Done!
```

---

## 🧪 Testing

Run the full test suite:

```bash
python -m pytest tests/ -v
```

Test results (23 tests):

```text
TestProductSchema       — 6 tests ✓  (Pydantic schema validation)
TestSettings            — 4 tests ✓  (Configuration + error handling)
TestPDFProcessor        — 4 tests ✓  (PDF loading + image conversion)
TestImageProcessor      — 5 tests ✓  (Resize + Base64 encoding)
TestExcelExporter       — 3 tests ✓  (Excel generation + formatting)
TestIntegration         — 1 test  ✓  (Full pipeline, needs API key)
```

---

## 💰 API Cost Estimation

| Catalogue Size | API Calls | Estimated Cost |
|---------------|-----------|----------------|
| 4 pages (POC sample) | ~5 | $0.10 – $0.25 |
| 50 pages | ~55 | $1.00 – $3.00 |
| 200 pages | ~210 | $4.00 – $12.00 |
| 300 pages | ~310 | $6.00 – $18.00 |

*Costs based on GPT-4o Vision pricing. Actual costs depend on page complexity and product density.*

---

## 🎯 Use Cases

This system can automate:

- **Supplier catalogue extraction** — Digitize multi-brand product catalogues
- **Price list processing** — Extract pricing from PDF price sheets
- **Product onboarding** — Import product data into e-commerce platforms
- **ERP data migration** — Convert legacy PDF documents to structured data
- **Inventory automation** — Bulk-extract specs for inventory systems
- **Document digitization** — Transform any structured PDF into Excel/CSV

---

## 🔮 Future Improvements

- **LangGraph** workflow orchestration for complex multi-step pipelines
- **Human-in-the-loop** approval node for low-confidence extractions
- **Batch processing queue** for handling 30+ brand catalogues
- **Vector database storage** for extracted product embeddings
- **FastAPI endpoint** for REST API access
- **Web dashboard** for upload, monitoring, and results viewing
- **Multi-model support** — Claude, Gemini Vision as alternatives
- **Incremental processing** — Track changes between catalogue versions

---

## 👨‍💻 Author

Built by **Owais Ansari**

Focused on:

- Agentic AI Systems
- LLM Applications
- Workflow Automation
- Production AI Engineering

GitHub: https://github.com/Owais573