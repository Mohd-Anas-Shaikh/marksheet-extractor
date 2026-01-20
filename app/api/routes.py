from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from typing import Annotated
from app.api.dependencies import validate_file, verify_api_key
from app.schemas.marksheet import ExtractionResponse, BatchExtractionResponse
from app.services.extractor import get_extractor

router = APIRouter(prefix="/api/v1", tags=["extraction"])


@router.post("/extract", response_model=ExtractionResponse)
async def extract_marksheet(
    file: Annotated[UploadFile, File()],
    _: str | None = Depends(verify_api_key),
    validated_file: UploadFile = Depends(validate_file),
):
    try:
        extractor = get_extractor()
        content = await validated_file.read()
        extracted_data, processing_time = await extractor.extract(content, validated_file.filename)
        
        return ExtractionResponse(
            success=True,
            filename=validated_file.filename,
            data=extracted_data,
            processing_time_ms=processing_time,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Extraction failed: {str(e)}")


@router.post("/extract/batch", response_model=BatchExtractionResponse)
async def extract_batch(
    files: Annotated[list[UploadFile], File()],
    _: str | None = Depends(verify_api_key),
):
    if len(files) > 10:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Maximum 10 files allowed")
    
    if len(files) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one file required")
    
    extractor = get_extractor()
    results = []
    successful = 0
    failed = 0
    
    for file in files:
        try:
            if not file.filename:
                results.append({"success": False, "filename": "unknown", "error": "Filename required"})
                failed += 1
                continue
            
            extension = file.filename.lower().split(".")[-1]
            if extension not in {"jpg", "jpeg", "png", "pdf"}:
                results.append({"success": False, "filename": file.filename, "error": f"Invalid format: {extension}"})
                failed += 1
                continue
            
            content = await file.read()
            if len(content) / (1024 * 1024) > 10:
                results.append({"success": False, "filename": file.filename, "error": "File too large"})
                failed += 1
                continue
            
            extracted_data, processing_time = await extractor.extract(content, file.filename)
            results.append(ExtractionResponse(
                success=True,
                filename=file.filename,
                data=extracted_data,
                processing_time_ms=processing_time,
            ))
            successful += 1
            
        except Exception as e:
            results.append({"success": False, "filename": file.filename or "unknown", "error": str(e)})
            failed += 1
    
    return BatchExtractionResponse(
        success=failed == 0,
        total_files=len(files),
        successful_extractions=successful,
        failed_extractions=failed,
        results=results,
    )


@router.get("/health")
async def health_check():
    from app.core.config import get_settings
    settings = get_settings()
    return {"status": "healthy", "version": settings.APP_VERSION, "model": settings.LLM_MODEL}
