# Marksheet Extractor API

REST API for extracting structured data from marksheets. Upload an image or PDF, get back JSON with all the details - candidate info, subjects, marks, grades, everything.

Built with FastAPI, Tesseract OCR, and Ollama. Runs locally, no cloud API costs.

## What it does

- Accepts marksheet images (JPG, PNG) or PDFs
- OCR extracts text, LLM structures it into JSON
- Returns confidence scores for each extracted field
- Handles batch uploads (up to 10 files)

## Setup

### Requirements

- Python 3.11+
- Tesseract OCR
- Ollama
- Poppler (for PDFs)

### Install dependencies

```bash
# macOS
brew install tesseract poppler ollama

# Ubuntu/Debian
sudo apt-get install tesseract-ocr poppler-utils
# For Ollama: curl -fsSL https://ollama.com/install.sh | sh
```

### Pull the model

```bash
ollama pull gemma3:4b
```

### Project setup

```bash
git clone https://github.com/yourusername/marksheet-extractor.git
cd marksheet-extractor

python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Run

```bash
# Terminal 1 - start ollama
ollama serve

# Terminal 2 - start the API
uvicorn app.main:app --reload
```

Open http://localhost:8000 for the demo UI, or http://localhost:8000/docs for API docs.

## API

### POST /api/v1/extract

Upload a single marksheet.

```bash
curl -X POST http://localhost:8000/api/v1/extract \
  -F "file=@marksheet.jpg"
```

### POST /api/v1/extract/batch

Upload multiple files (max 10).

```bash
curl -X POST http://localhost:8000/api/v1/extract/batch \
  -F "files=@mark1.jpg" \
  -F "files=@mark2.pdf"
```

### GET /api/v1/health

Health check endpoint.

## Response format

```json
{
  "success": true,
  "filename": "marksheet.jpg",
  "data": {
    "candidate_details": {
      "name": {"value": "Rahul Kumar", "confidence": 0.95},
      "father_name": {"value": "Ramesh Kumar", "confidence": 0.92},
      "roll_number": {"value": "12345678", "confidence": 0.98},
      "board_university": {"value": "CBSE", "confidence": 0.96}
    },
    "subjects": [
      {
        "subject_name": {"value": "Mathematics", "confidence": 0.96},
        "max_marks": {"value": "100", "confidence": 0.98},
        "obtained_marks": {"value": "85", "confidence": 0.95},
        "grade": {"value": "A", "confidence": 0.90}
      }
    ],
    "overall_result": {
      "percentage": {"value": "84%", "confidence": 0.96},
      "result": {"value": "PASS", "confidence": 0.99},
      "division": {"value": "First", "confidence": 0.94}
    }
  },
  "processing_time_ms": 3200
}
```

Each field has a confidence score (0-1). Higher means more certain about the extraction.

## Confidence scores

The LLM assigns confidence based on:
- How clearly the text was read by OCR
- Whether the value matches expected formats (dates, numbers, etc.)
- Consistency with other extracted fields

Rough guide:
- 0.9+ = very confident
- 0.7-0.9 = good, probably correct
- 0.5-0.7 = check manually
- <0.5 = uncertain or missing

## Project layout

```
app/
├── main.py          # FastAPI app, demo page
├── api/
│   ├── routes.py    # endpoints
│   └── dependencies.py
├── core/
│   └── config.py    # settings
├── schemas/
│   └── marksheet.py # response models
└── services/
    └── extractor.py # OCR + LLM logic
```

## Config

Settings in `.env` or environment variables:

```
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=gemma3:4b
```

Optional API auth:
```
API_KEY_ENABLED=true
API_KEY=your-secret-key
```

## Testing

```bash
pytest tests/ -v
```

## Limitations

- Max file size: 10MB
- PDFs: only first 3 pages processed
- OCR works best with clear, high-contrast images
- Processing time depends on your hardware (GPU helps a lot)

## Tech stack

- FastAPI
- Tesseract OCR
- Ollama + Gemma 3 4B
- pdf2image
- Pydantic
