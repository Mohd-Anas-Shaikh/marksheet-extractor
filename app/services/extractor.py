import json
import time
import httpx
import pytesseract
from pdf2image import convert_from_bytes
from PIL import Image
import io
from app.core.config import get_settings
from app.schemas.marksheet import (
    ExtractedMarksheet, CandidateDetails, SubjectMarks,
    OverallResult, IssueDetails, FieldWithConfidence,
)

settings = get_settings()

EXTRACTION_PROMPT = """Extract marksheet data as JSON. Each field needs "value" and "confidence" (0-1).

Example output:
{
  "candidate_details": {
    "name": {"value": "STUDENT NAME", "confidence": 0.9},
    "father_name": {"value": "FATHER NAME", "confidence": 0.9},
    "mother_name": {"value": null, "confidence": 0.0},
    "roll_number": {"value": "12345", "confidence": 0.95},
    "registration_number": {"value": null, "confidence": 0.0},
    "date_of_birth": {"value": null, "confidence": 0.0},
    "exam_year": {"value": "2024", "confidence": 0.9},
    "board_university": {"value": "CBSE", "confidence": 0.9},
    "institution": {"value": "SCHOOL NAME", "confidence": 0.8}
  },
  "subjects": [
    {"subject_name": {"value": "MATH", "confidence": 0.9}, "max_marks": {"value": "100", "confidence": 0.9}, "obtained_marks": {"value": "85", "confidence": 0.9}, "grade": {"value": null, "confidence": 0.0}}
  ],
  "overall_result": {
    "total_max_marks": {"value": null, "confidence": 0.0},
    "total_obtained_marks": {"value": null, "confidence": 0.0},
    "percentage": {"value": null, "confidence": 0.0},
    "result": {"value": "PASS", "confidence": 0.9},
    "division": {"value": null, "confidence": 0.0},
    "rank": {"value": null, "confidence": 0.0}
  },
  "issue_details": {"issue_date": {"value": null, "confidence": 0.0}, "issue_place": {"value": null, "confidence": 0.0}},
  "document_type": {"value": "Marksheet", "confidence": 0.95}
}

Return ONLY JSON, no explanations."""


class MarksheetExtractor:
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.LLM_MODEL
    
    def _ocr(self, image):
        return pytesseract.image_to_string(image, lang='eng').strip()
    
    def _pdf_to_images(self, pdf_bytes):
        return convert_from_bytes(pdf_bytes, dpi=200)
    
    def _default_response(self):
        empty = {"value": None, "confidence": 0.0}
        return {
            "candidate_details": {k: empty for k in ["name", "father_name", "mother_name", "roll_number", 
                "registration_number", "date_of_birth", "exam_year", "board_university", "institution"]},
            "subjects": [],
            "overall_result": {k: empty for k in ["total_max_marks", "total_obtained_marks", 
                "percentage", "result", "division", "rank"]},
            "issue_details": {"issue_date": empty, "issue_place": empty},
            "document_type": {"value": "Unknown", "confidence": 0.0},
        }
    
    def _normalize_field(self, value):
        if isinstance(value, dict) and "value" in value and "confidence" in value:
            return value
        if value is None:
            return {"value": None, "confidence": 0.0}
        return {"value": str(value), "confidence": 0.8}
    
    def _normalize_response(self, data):
        if "candidate_details" in data:
            for key in data["candidate_details"]:
                data["candidate_details"][key] = self._normalize_field(data["candidate_details"][key])
        
        if "subjects" in data:
            for i, subj in enumerate(data["subjects"]):
                for key in subj:
                    data["subjects"][i][key] = self._normalize_field(subj[key])
        
        if "overall_result" in data:
            for key in data["overall_result"]:
                data["overall_result"][key] = self._normalize_field(data["overall_result"][key])
        
        if "issue_details" in data:
            for key in data["issue_details"]:
                data["issue_details"][key] = self._normalize_field(data["issue_details"][key])
        
        if "document_type" in data:
            data["document_type"] = self._normalize_field(data["document_type"])
        
        return data
    
    def _parse_response(self, text):
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        
        try:
            data = json.loads(text.strip())
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}") + 1
            if start != -1 and end > start:
                data = json.loads(text[start:end])
            else:
                raise ValueError("Could not parse JSON from response")
        
        return self._normalize_response(data)
    
    async def extract_from_image(self, image):
        ocr_text = self._ocr(image)
        if not ocr_text:
            raise ValueError("OCR could not extract text from image")
        
        prompt = f"{EXTRACTION_PROMPT}\n\nMarksheet text:\n---\n{ocr_text}\n---"
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False, "options": {"temperature": 0.1}},
            )
            
            if response.status_code != 200:
                raise ValueError(f"Ollama error: {response.status_code}")
            
            return self._parse_response(response.json()["response"])
    
    async def extract(self, file_bytes, filename):
        start_time = time.time()
        extension = filename.lower().split(".")[-1]
        
        if extension == "pdf":
            images = self._pdf_to_images(file_bytes)
        elif extension in {"jpg", "jpeg", "png"}:
            images = [Image.open(io.BytesIO(file_bytes))]
        else:
            raise ValueError(f"Unsupported format: {extension}")
        
        results = []
        for img in images[:3]:
            results.append(await self.extract_from_image(img))
        
        final = results[0] if results else self._default_response()
        
        extracted = ExtractedMarksheet(
            candidate_details=CandidateDetails(**final["candidate_details"]),
            subjects=[SubjectMarks(**s) for s in final.get("subjects", [])],
            overall_result=OverallResult(**final["overall_result"]),
            issue_details=IssueDetails(**final["issue_details"]),
            document_type=FieldWithConfidence(**final["document_type"]),
        )
        
        return extracted, (time.time() - start_time) * 1000


_extractor = None

def get_extractor():
    global _extractor
    if _extractor is None:
        _extractor = MarksheetExtractor()
    return _extractor
