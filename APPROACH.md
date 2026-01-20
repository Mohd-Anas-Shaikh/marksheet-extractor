# Approach

How the marksheet extraction works and why I built it this way.

## The Problem

Marksheets come in dozens of formats - CBSE, state boards, universities, each with their own layout. Building rules for each format would be a nightmare to maintain. Instead, I use OCR + LLM to handle any format.

## How It Works

```
Image/PDF → OCR (Tesseract) → Raw Text → LLM (Ollama) → Structured JSON
```

1. **OCR Stage**: Tesseract extracts all text from the image. PDFs get converted to images first (200 DPI).

2. **LLM Stage**: The raw OCR text goes to Gemma 3 running locally via Ollama. The prompt tells it exactly what fields to look for and asks it to return JSON with confidence scores.

3. **Validation**: Pydantic checks the response matches our schema before returning.

## Why This Approach?

I considered a few alternatives:

**Cloud Vision APIs (GPT-4V, Gemini Vision)**: Would work well but have rate limits and costs. For a project that needs to handle many documents without worrying about API bills, local is better.

**Pure Regex/Rules**: Would be faster but breaks easily. Marksheets have too much variation - different boards use different terminology, layouts change year to year.

**Template Matching**: Only works if you know the exact format ahead of time. Not generalizable.

The OCR + local LLM combo works on any marksheet format without needing format-specific rules, and runs entirely on your machine.

## Confidence Scoring

Each extracted field gets a confidence score (0 to 1). The LLM assigns these based on:

- **Text clarity**: Blurry or unclear text gets lower confidence
- **Format matching**: Standard patterns like dates or roll numbers get higher confidence
- **Context**: If surrounding fields make sense together, higher confidence

The scores aren't perfect - they're the model's best guess. But they help flag fields that might need human review. Anything below 0.7 is worth double-checking.

## Architecture

Kept it simple:

```
app/
├── main.py           # FastAPI setup, demo UI
├── api/routes.py     # HTTP endpoints
├── services/extractor.py  # Core extraction logic
├── schemas/          # Pydantic models
└── core/config.py    # Settings
```

The extractor is a singleton - initializes once, reuses for all requests. FastAPI handles concurrent requests fine since the LLM call is async.

## Trade-offs

**Processing time**: Local LLM is slower than cloud APIs. Takes 3-5 seconds per page depending on hardware.

**Accuracy**: Depends on image quality. Blurry or low-contrast images struggle.

**Multi-page PDFs**: Currently only processes first 3 pages. Most marksheets are single page anyway.

## What I'd Improve

Given more time:

1. **Image preprocessing**: Auto-enhance contrast before sending to LLM
2. **Caching**: Store results for duplicate uploads
3. **Better error messages**: Currently errors are generic
4. **Field validation**: Post-processing rules for obvious mistakes (like percentage > 100)

## Why Ollama + Gemma

Free, runs locally, no API keys to manage. Gemma 3 4B is small enough to run on most machines and handles text parsing well. Could swap in a larger model if accuracy becomes an issue.
