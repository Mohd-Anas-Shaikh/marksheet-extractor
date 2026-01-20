from pydantic import BaseModel, Field
from typing import Optional


class FieldWithConfidence(BaseModel):
    value: Optional[str] = None
    confidence: float = Field(ge=0, le=1)


class CandidateDetails(BaseModel):
    name: FieldWithConfidence
    father_name: FieldWithConfidence
    mother_name: FieldWithConfidence
    roll_number: FieldWithConfidence
    registration_number: FieldWithConfidence
    date_of_birth: FieldWithConfidence
    exam_year: FieldWithConfidence
    board_university: FieldWithConfidence
    institution: FieldWithConfidence


class SubjectMarks(BaseModel):
    subject_name: FieldWithConfidence
    max_marks: FieldWithConfidence
    obtained_marks: FieldWithConfidence
    grade: FieldWithConfidence


class OverallResult(BaseModel):
    total_max_marks: FieldWithConfidence
    total_obtained_marks: FieldWithConfidence
    percentage: FieldWithConfidence
    result: FieldWithConfidence
    division: FieldWithConfidence
    rank: FieldWithConfidence


class IssueDetails(BaseModel):
    issue_date: FieldWithConfidence
    issue_place: FieldWithConfidence


class ExtractedMarksheet(BaseModel):
    candidate_details: CandidateDetails
    subjects: list[SubjectMarks]
    overall_result: OverallResult
    issue_details: IssueDetails
    document_type: FieldWithConfidence


class ExtractionResponse(BaseModel):
    success: bool = True
    filename: str
    data: ExtractedMarksheet
    processing_time_ms: float


class BatchExtractionResponse(BaseModel):
    success: bool = True
    total_files: int
    successful_extractions: int
    failed_extractions: int
    results: list


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[str] = None
