"""
Resume Upload API endpoints for PDF processing
Handles file upload, parsing, and field editing
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
import asyncio
import json

from src.core.pdf_service import get_pdf_processor, process_resume_pdf, PDFProcessingError
from src.core.enhanced_config import is_feature_enabled
from src.data.models import ResumeModel
from src.data.data_manager import DataManager
from src.utils.logger import get_logger
from src.templates.pdf_upload import PDF_UPLOAD_HTML_TEMPLATE

logger = get_logger(__name__, "upload_api")

router = APIRouter(prefix="/api/v1/upload", tags=["Resume Upload"])

class ParsedResumeResponse(BaseModel):
    """Response model for parsed resume data"""
    success: bool
    resume_id: Optional[str] = None
    filename: str
    extracted_fields: Dict[str, Any]
    confidence_scores: Dict[str, float]
    suggestions: List[str] = Field(default_factory=list)
    processing_time: float
    metadata: Dict[str, Any]

class ResumeFieldUpdate(BaseModel):
    """Model for updating parsed resume fields"""
    resume_id: str
    field_updates: Dict[str, Any]
    save_to_profile: bool = True

class ResumeUploadStats(BaseModel):
    """Statistics for resume upload feature"""
    feature_enabled: bool
    supported_formats: List[str]
    max_file_size_mb: int
    supported_fields: List[str]
    ocr_available: bool

@router.get("/resume/interface", response_class=HTMLResponse)
async def get_upload_interface():
    """
    Serve the web interface for PDF upload and editing
    """
    return HTMLResponse(content=PDF_UPLOAD_HTML_TEMPLATE)

@router.get("/stats", response_model=ResumeUploadStats)
async def get_upload_stats():
    """Get resume upload feature statistics and capabilities"""
    try:
        processor = get_pdf_processor()
        stats = processor.get_processing_stats()

        return ResumeUploadStats(
            feature_enabled=stats['feature_enabled'],
            supported_formats=['pdf'],
            max_file_size_mb=stats['config'].get('max_file_size_mb', 50),
            supported_fields=stats['supported_fields'],
            ocr_available=stats['ocr_available']
        )
    except Exception as e:
        logger.error(f"Failed to get upload stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get upload statistics: {str(e)}")

@router.post("/resume/pdf", response_model=ParsedResumeResponse)
async def upload_resume_pdf(
    file: UploadFile = File(...),
    auto_save: bool = Form(False),
    resume_id: Optional[str] = Form(None)
):
    """
    Upload and parse a PDF resume

    - **file**: PDF resume file to upload
    - **auto_save**: Whether to automatically save parsed data to resume database
    - **resume_id**: Optional custom resume ID, generated if not provided
    """
    if not is_feature_enabled('pdf_processing'):
        raise HTTPException(
            status_code=503,
            detail="PDF processing feature is currently disabled"
        )

    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    try:
        import time
        start_time = time.time()

        # Read file data
        file_data = await file.read()

        # Process the PDF
        result = await process_resume_pdf(file_data, file.filename)

        processing_time = time.time() - start_time

        if not result['success']:
            raise HTTPException(
                status_code=422,
                detail=f"PDF processing failed: {result.get('error', 'Unknown error')}"
            )

        # Extract parsed data
        parsed_fields = result['parsed_fields']
        confidence_scores = parsed_fields.get('metadata', {}).get('confidence_scores', {})

        # Generate resume ID if not provided
        if not resume_id:
            import uuid
            resume_id = f"pdf_{uuid.uuid4().hex[:12]}"

        # Generate suggestions for improvement
        suggestions = _generate_parsing_suggestions(parsed_fields, confidence_scores)

        # Auto-save if requested
        if auto_save:
            try:
                await _save_parsed_resume(resume_id, parsed_fields, result)
                logger.info(f"Auto-saved parsed resume: {resume_id}")
            except Exception as e:
                logger.warning(f"Auto-save failed for {resume_id}: {str(e)}")
                suggestions.append("Auto-save failed - you can manually save the parsed data using the update endpoint")

        response = ParsedResumeResponse(
            success=True,
            resume_id=resume_id,
            filename=file.filename,
            extracted_fields=parsed_fields,
            confidence_scores=confidence_scores,
            suggestions=suggestions,
            processing_time=processing_time,
            metadata={
                'file_size': len(file_data),
                'processing_method': result.get('processing_metadata', {}).get('processing_method', 'PyMuPDF'),
                'ocr_used': result.get('processing_metadata', {}).get('ocr_used', False),
                'extraction_timestamp': result.get('processing_metadata', {}).get('processed_at')
            }
        )

        logger.info(f"Successfully processed PDF resume: {file.filename} -> {resume_id}")
        return response

    except HTTPException:
        raise
    except PDFProcessingError as e:
        logger.error(f"PDF processing error: {str(e)}")
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error processing PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal processing error: {str(e)}")

@router.put("/resume/update-fields")
async def update_parsed_fields(update_request: ResumeFieldUpdate):
    """
    Update parsed resume fields after manual review/editing

    - **resume_id**: ID of the resume to update
    - **field_updates**: Dictionary of field updates
    - **save_to_profile**: Whether to save updates to the resume profile
    """
    if not is_feature_enabled('pdf_processing'):
        raise HTTPException(
            status_code=503,
            detail="PDF processing feature is currently disabled"
        )

    try:
        data_manager = DataManager()

        # Check if resume exists if we're saving to profile
        if update_request.save_to_profile:
            existing_resume = data_manager.get_resume(update_request.resume_id)
            if not existing_resume:
                # Create new resume with updated fields
                resume_data = {
                    'resume_id': update_request.resume_id,
                    **update_request.field_updates
                }

                # Validate and create resume
                resume_model = ResumeModel(**resume_data)
                success = data_manager.create_resume(resume_model)

                if not success:
                    raise HTTPException(status_code=500, detail="Failed to create resume profile")

                logger.info(f"Created new resume profile: {update_request.resume_id}")
            else:
                # Update existing resume
                for field, value in update_request.field_updates.items():
                    setattr(existing_resume, field, value)

                success = data_manager.update_resume(existing_resume)
                if not success:
                    raise HTTPException(status_code=500, detail="Failed to update resume profile")

                logger.info(f"Updated resume profile: {update_request.resume_id}")

        return {
            'success': True,
            'resume_id': update_request.resume_id,
            'updated_fields': list(update_request.field_updates.keys()),
            'saved_to_profile': update_request.save_to_profile,
            'message': 'Resume fields updated successfully'
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update resume fields: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update fields: {str(e)}")

@router.get("/resume/{resume_id}/parsed-data")
async def get_parsed_resume_data(resume_id: str):
    """
    Get cached parsed resume data if available

    - **resume_id**: ID of the resume
    """
    if not is_feature_enabled('pdf_processing'):
        raise HTTPException(
            status_code=503,
            detail="PDF processing feature is currently disabled"
        )

    try:
        from src.core.cache_service import get_cache_service

        cache = get_cache_service()

        # Try to get from parsed resume cache
        cached_data = cache.get_cached_parsed_resume(resume_id)

        if not cached_data:
            # Try to get from regular resume data
            data_manager = DataManager()
            resume = data_manager.get_resume(resume_id)

            if not resume:
                raise HTTPException(status_code=404, detail="Resume not found")

            return {
                'success': True,
                'resume_id': resume_id,
                'data': resume.dict(),
                'source': 'resume_database',
                'cached': False
            }

        return {
            'success': True,
            'resume_id': resume_id,
            'data': cached_data,
            'source': 'parsed_cache',
            'cached': True
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get parsed resume data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve data: {str(e)}")

def _generate_parsing_suggestions(parsed_fields: Dict[str, Any], confidence_scores: Dict[str, float]) -> List[str]:
    """Generate suggestions for improving parsed data"""
    suggestions = []

    # Check for low confidence fields
    low_confidence_threshold = 0.5
    for field, confidence in confidence_scores.items():
        if confidence < low_confidence_threshold:
            suggestions.append(f"Please review and verify the '{field}' field - confidence is low ({confidence:.1%})")

    # Check for missing important fields
    important_fields = ['name', 'email', 'phone', 'skills']
    for field in important_fields:
        if not parsed_fields.get(field):
            suggestions.append(f"Consider adding '{field}' information if available")

    # Check for skills
    skills = parsed_fields.get('skills', [])
    if len(skills) < 3:
        suggestions.append("Consider adding more technical skills to improve job matching")

    # Check for experience
    experience = parsed_fields.get('experience', {})
    if not experience.get('years_experience') or experience.get('years_experience', 0) == 0:
        suggestions.append("Please verify years of experience information")

    # Check for education
    education = parsed_fields.get('education', [])
    if not education:
        suggestions.append("Consider adding education information if applicable")

    return suggestions

async def _save_parsed_resume(resume_id: str, parsed_fields: Dict[str, Any], processing_result: Dict[str, Any]):
    """Save parsed resume data to the database"""
    try:
        # Prepare resume data
        resume_data = {
            'resume_id': resume_id,
            'name': parsed_fields.get('name'),
            'email': parsed_fields.get('email'),
            'phone': parsed_fields.get('phone'),
            'skills': parsed_fields.get('skills', []),
            'years_experience': parsed_fields.get('experience', {}).get('years_experience', 0),
            'location': parsed_fields.get('location'),
            'summary': parsed_fields.get('summary')
        }

        # Add education if available
        education = parsed_fields.get('education', [])
        if education:
            resume_data['education'] = education[0].get('degree', '') + ' ' + education[0].get('field', '')

        # Add certifications if available
        certifications = parsed_fields.get('certifications', [])
        if certifications:
            resume_data['certifications'] = certifications

        # Remove None values
        resume_data = {k: v for k, v in resume_data.items() if v is not None}

        # Create resume model
        resume_model = ResumeModel(**resume_data)

        # Save to database
        data_manager = DataManager()
        success = data_manager.create_resume(resume_model)

        if success:
            # Cache the parsed data
            from src.core.cache_service import get_cache_service
            cache = get_cache_service()
            cache.cache_parsed_resume(resume_id, parsed_fields)

            logger.info(f"Saved parsed resume to database and cache: {resume_id}")

        return success

    except Exception as e:
        logger.error(f"Failed to save parsed resume {resume_id}: {str(e)}")
        raise