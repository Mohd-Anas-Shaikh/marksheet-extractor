import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
import io
from app.main import app
from app.schemas.marksheet import (
    ExtractedMarksheet, CandidateDetails, SubjectMarks,
    OverallResult, IssueDetails, FieldWithConfidence,
)

client = TestClient(app)


def create_mock_extracted_data():
    return ExtractedMarksheet(
        candidate_details=CandidateDetails(
            name=FieldWithConfidence(value="John Doe", confidence=0.95),
            father_name=FieldWithConfidence(value="Robert Doe", confidence=0.90),
            mother_name=FieldWithConfidence(value="Jane Doe", confidence=0.88),
            roll_number=FieldWithConfidence(value="12345", confidence=0.98),
            registration_number=FieldWithConfidence(value="REG2024001", confidence=0.92),
            date_of_birth=FieldWithConfidence(value="01/01/2000", confidence=0.85),
            exam_year=FieldWithConfidence(value="2024", confidence=0.97),
            board_university=FieldWithConfidence(value="CBSE", confidence=0.94),
            institution=FieldWithConfidence(value="Delhi Public School", confidence=0.89),
        ),
        subjects=[
            SubjectMarks(
                subject_name=FieldWithConfidence(value="Mathematics", confidence=0.96),
                max_marks=FieldWithConfidence(value="100", confidence=0.98),
                obtained_marks=FieldWithConfidence(value="85", confidence=0.95),
                grade=FieldWithConfidence(value="A", confidence=0.90),
            ),
        ],
        overall_result=OverallResult(
            total_max_marks=FieldWithConfidence(value="500", confidence=0.97),
            total_obtained_marks=FieldWithConfidence(value="420", confidence=0.95),
            percentage=FieldWithConfidence(value="84%", confidence=0.96),
            result=FieldWithConfidence(value="PASS", confidence=0.99),
            division=FieldWithConfidence(value="First", confidence=0.94),
            rank=FieldWithConfidence(value=None, confidence=0.0),
        ),
        issue_details=IssueDetails(
            issue_date=FieldWithConfidence(value="15/06/2024", confidence=0.85),
            issue_place=FieldWithConfidence(value="New Delhi", confidence=0.80),
        ),
        document_type=FieldWithConfidence(value="Marksheet", confidence=0.98),
    )


class TestHealthEndpoint:
    def test_health_check(self):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestExtractEndpoint:
    def test_extract_no_file(self):
        response = client.post("/api/v1/extract")
        assert response.status_code == 422  # Validation error

    def test_extract_invalid_format(self):
        response = client.post(
            "/api/v1/extract",
            files={"file": ("test.txt", io.BytesIO(b"text"), "text/plain")},
        )
        assert response.status_code == 400

    def test_extract_file_too_large(self):
        large_content = b"x" * (11 * 1024 * 1024)
        response = client.post(
            "/api/v1/extract",
            files={"file": ("large.jpg", io.BytesIO(large_content), "image/jpeg")},
        )
        assert response.status_code == 413

    @patch("app.api.routes.get_extractor")
    def test_extract_success(self, mock_get_extractor):
        mock_extractor = MagicMock()
        mock_extractor.extract = AsyncMock(return_value=(create_mock_extracted_data(), 1500.0))
        mock_get_extractor.return_value = mock_extractor

        from PIL import Image
        img = Image.new("RGB", (1, 1), color="white")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        response = client.post("/api/v1/extract", files={"file": ("test.png", img_bytes, "image/png")})
        assert response.status_code == 200
        assert response.json()["success"] is True


class TestBatchExtractEndpoint:
    def test_batch_no_files(self):
        response = client.post("/api/v1/extract/batch", files=[])
        assert response.status_code == 422

    def test_batch_too_many_files(self):
        files = [("files", (f"test{i}.jpg", io.BytesIO(b"x"), "image/jpeg")) for i in range(11)]
        response = client.post("/api/v1/extract/batch", files=files)
        assert response.status_code == 400


class TestDemoPage:
    def test_demo_page_loads(self):
        response = client.get("/")
        assert response.status_code == 200
        assert "Marksheet Extractor" in response.text


class TestAPIDocumentation:
    def test_openapi_schema(self):
        response = client.get("/openapi.json")
        assert response.status_code == 200

    def test_swagger_docs(self):
        response = client.get("/docs")
        assert response.status_code == 200
