"""
PDF Processing Service for Resume Matcher
Handles PDF upload, parsing, field extraction with OCR fallback
"""

import os
import io
import hashlib
import asyncio
import tempfile
from typing import Dict, Any, Optional, List, BinaryIO, Tuple
from pathlib import Path
from datetime import datetime
import json

from src.core.enhanced_config import get_enhanced_config_manager, is_feature_enabled
from src.core.cache_service import get_cache_service
from src.utils.logger import get_logger

logger = get_logger(__name__, "pdf")

class PDFProcessingError(Exception):
    """Custom exception for PDF processing errors"""
    pass

class PDFFieldExtractor:
    """Smart field extraction from PDF text using patterns and ML"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_pdf_processing_config()
        self.supported_fields = self.config.get('supported_fields', [])

    def extract_fields(self, text: str, filename: str = None) -> Dict[str, Any]:
        """Extract structured fields from PDF text"""
        extracted_data = {
            'name': self._extract_name(text),
            'email': self._extract_email(text),
            'phone': self._extract_phone(text),
            'skills': self._extract_skills(text),
            'experience': self._extract_experience(text),
            'education': self._extract_education(text),
            'certifications': self._extract_certifications(text),
            'location': self._extract_location(text),
            'summary': self._extract_summary(text)
        }

        # Add metadata
        extracted_data['metadata'] = {
            'filename': filename,
            'extraction_timestamp': datetime.now().isoformat(),
            'confidence_scores': self._calculate_confidence_scores(extracted_data),
            'extraction_method': 'pattern_matching'
        }

        return extracted_data

    def _extract_name(self, text: str) -> Optional[str]:
        """Extract candidate name from text"""
        import re

        # Look for name patterns at the beginning of document
        lines = text.strip().split('\n')[:10]  # Check first 10 lines

        name_patterns = [
            r'^([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*$',  # Full name on single line
            r'Name:\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',  # Name: John Doe
            r'([A-Z][A-Z\s]+[A-Z])\s*\n',  # ALL CAPS name
        ]

        for line in lines:
            line = line.strip()
            if not line:
                continue

            for pattern in name_patterns:
                match = re.search(pattern, line)
                if match:
                    name = match.group(1).strip()
                    # Validate it looks like a real name
                    if 2 <= len(name.split()) <= 4 and name.replace(' ', '').isalpha():
                        return name

        return None

    def _extract_email(self, text: str) -> Optional[str]:
        """Extract email address from text"""
        import re

        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        matches = re.findall(email_pattern, text)

        if matches:
            # Return the first valid email found
            return matches[0]

        return None

    def _extract_phone(self, text: str) -> Optional[str]:
        """Extract phone number from text"""
        import re

        phone_patterns = [
            r'\+?1?[-.\s]?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})',
            r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b',
            r'\(\d{3}\)\s*\d{3}[-.\s]?\d{4}'
        ]

        for pattern in phone_patterns:
            matches = re.findall(pattern, text)
            if matches:
                if isinstance(matches[0], tuple):
                    return f"({matches[0][0]}) {matches[0][1]}-{matches[0][2]}"
                else:
                    return matches[0]

        return None

    def _extract_skills(self, text: str) -> List[str]:
        """Extract technical skills from text"""
        # Common technical skills to look for
        skill_keywords = [
            # Programming languages
            'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'php', 'ruby', 'go', 'rust',
            'swift', 'kotlin', 'scala', 'r', 'matlab', 'sql', 'html', 'css',

            # Frameworks
            'react', 'angular', 'vue', 'django', 'flask', 'spring', 'express', 'fastapi', 'rails',
            'laravel', 'bootstrap', 'jquery', 'nodejs', 'nextjs', 'gatsby',

            # Databases
            'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch', 'oracle', 'sqlite',
            'dynamodb', 'cassandra', 'neo4j',

            # Tools & Technologies
            'docker', 'kubernetes', 'jenkins', 'git', 'github', 'gitlab', 'aws', 'azure', 'gcp',
            'terraform', 'ansible', 'vagrant', 'linux', 'ubuntu', 'centos', 'nginx', 'apache',

            # Data Science & ML
            'pandas', 'numpy', 'scikit-learn', 'tensorflow', 'pytorch', 'keras', 'jupyter',
            'matplotlib', 'seaborn', 'tableau', 'powerbi', 'spark', 'hadoop', 'kafka',

            # Methodologies
            'agile', 'scrum', 'kanban', 'devops', 'cicd', 'tdd', 'bdd', 'microservices', 'api'
        ]

        found_skills = []
        text_lower = text.lower()

        for skill in skill_keywords:
            if skill in text_lower:
                # Add the skill in proper case
                found_skills.append(skill.title())

        # Remove duplicates and return
        return list(set(found_skills))

    def _extract_experience(self, text: str) -> Dict[str, Any]:
        """Extract work experience information"""
        import re

        # Look for years of experience
        exp_patterns = [
            r'(\d+)[\+]?\s*(?:years?|yrs?)\s*(?:of\s*)?experience',
            r'experience[:\s]*(\d+)[\+]?\s*(?:years?|yrs?)',
            r'(\d+)[\+]?\s*(?:years?|yrs?)\s*in'
        ]

        years_experience = 0
        for pattern in exp_patterns:
            matches = re.findall(pattern, text.lower())
            if matches:
                years_experience = max(int(match) for match in matches if match.isdigit())
                break

        # Extract job titles (simple pattern matching)
        job_title_patterns = [
            r'(?:Senior|Junior|Lead|Principal)?\s*(?:Software\s*)?(?:Engineer|Developer|Programmer|Analyst|Manager|Director)',
            r'(?:Full\s*Stack|Frontend|Backend|DevOps|Data)\s*(?:Engineer|Developer)',
            r'(?:Product|Project)\s*Manager',
            r'(?:Data\s*Scientist|Machine\s*Learning\s*Engineer|AI\s*Engineer)'
        ]

        job_titles = []
        for pattern in job_title_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            job_titles.extend(matches)

        return {
            'years_experience': years_experience,
            'job_titles': list(set(job_titles))
        }

    def _extract_education(self, text: str) -> List[Dict[str, Any]]:
        """Extract education information"""
        import re

        # Look for degrees
        degree_patterns = [
            r'(Bachelor|Master|PhD|Doctorate|Associate)[\s\'s]*(?:of\s*)?(.*?)(?:\n|in|from|\d{4})',
            r'(B\.S\.|B\.A\.|M\.S\.|M\.A\.|Ph\.D\.|MBA)\.?\s*(.*?)(?:\n|in|from|\d{4})',
            r'(BS|BA|MS|MA|PhD|MBA)\s*(.*?)(?:\n|in|from|\d{4})'
        ]

        education = []
        for pattern in degree_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                degree_type = match[0].strip()
                field = match[1].strip() if len(match) > 1 else ""

                education.append({
                    'degree': degree_type,
                    'field': field
                })

        return education

    def _extract_certifications(self, text: str) -> List[str]:
        """Extract professional certifications"""
        import re

        cert_patterns = [
            r'AWS\s*Certified\s*.*',
            r'Microsoft\s*Certified\s*.*',
            r'Google\s*Cloud\s*.*',
            r'Certified\s*Kubernetes\s*.*',
            r'PMP\b',
            r'CISSP\b',
            r'CISA\b',
            r'CompTIA\s*.*'
        ]

        certifications = []
        for pattern in cert_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            certifications.extend(matches)

        return list(set(certifications))

    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location information"""
        import re

        # Look for city, state patterns
        location_patterns = [
            r'([A-Za-z\s]+),\s*([A-Z]{2})\b',  # City, ST
            r'([A-Za-z\s]+),\s*([A-Za-z\s]+)(?:\s+\d{5})?',  # City, State ZIP
            r'Location[:\s]*([A-Za-z\s,]+)',
            r'Based in[:\s]*([A-Za-z\s,]+)'
        ]

        for pattern in location_patterns:
            matches = re.findall(pattern, text)
            if matches:
                if isinstance(matches[0], tuple):
                    return f"{matches[0][0].strip()}, {matches[0][1].strip()}"
                else:
                    return matches[0].strip()

        return None

    def _extract_summary(self, text: str) -> Optional[str]:
        """Extract professional summary or objective"""
        import re

        # Look for summary sections
        summary_patterns = [
            r'(?:Professional\s*)?Summary[:\n](.*?)(?:\n\n|\n[A-Z])',
            r'Objective[:\n](.*?)(?:\n\n|\n[A-Z])',
            r'Profile[:\n](.*?)(?:\n\n|\n[A-Z])',
            r'About[:\n](.*?)(?:\n\n|\n[A-Z])'
        ]

        for pattern in summary_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
            if matches:
                summary = matches[0].strip()
                if len(summary) > 50:  # Ensure it's substantial
                    return summary[:500]  # Limit length

        # Fallback: extract first paragraph if it looks like a summary
        paragraphs = text.split('\n\n')
        for paragraph in paragraphs[:3]:
            paragraph = paragraph.strip()
            if 100 <= len(paragraph) <= 500 and 'experience' in paragraph.lower():
                return paragraph

        return None

    def _calculate_confidence_scores(self, extracted_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate confidence scores for extracted fields"""
        confidence_scores = {}

        for field, value in extracted_data.items():
            if field == 'metadata':
                continue

            if value is None or (isinstance(value, (list, dict)) and not value):
                confidence_scores[field] = 0.0
            elif field == 'name':
                # High confidence if name looks realistic
                confidence_scores[field] = 0.9 if value and len(value.split()) >= 2 else 0.5
            elif field == 'email':
                # High confidence for email if format is correct
                confidence_scores[field] = 0.95 if value and '@' in value else 0.0
            elif field == 'phone':
                # High confidence for phone if format is correct
                confidence_scores[field] = 0.9 if value else 0.0
            elif field == 'skills':
                # Confidence based on number of skills found
                confidence_scores[field] = min(len(value) * 0.1, 0.9) if value else 0.0
            else:
                # Default confidence
                confidence_scores[field] = 0.7 if value else 0.0

        return confidence_scores

class PDFProcessor:
    """Main PDF processing service"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_pdf_processing_config()
        self.cache = get_cache_service()
        self.field_extractor = PDFFieldExtractor()

        # Initialize libraries
        self._init_libraries()

    def _init_libraries(self):
        """Initialize PDF processing libraries"""
        try:
            import fitz  # PyMuPDF
            self.fitz = fitz
            logger.info("PyMuPDF initialized successfully")
        except ImportError:
            logger.error("PyMuPDF not installed: pip install PyMuPDF")
            raise PDFProcessingError("PyMuPDF library not available")

        # Optional OCR support
        self.ocr_available = False
        try:
            import pytesseract
            from PIL import Image
            self.pytesseract = pytesseract
            self.Image = Image
            self.ocr_available = True
            logger.info("OCR support available (Tesseract)")
        except ImportError:
            logger.warning("OCR not available: pip install pytesseract pillow")

    async def process_pdf(self, file_data: bytes, filename: str) -> Dict[str, Any]:
        """Process PDF file and extract structured data"""
        if not is_feature_enabled('pdf_processing'):
            raise PDFProcessingError("PDF processing feature is disabled")

        # Generate cache key
        file_hash = hashlib.md5(file_data).hexdigest()
        cache_key = f"pdf_processing:{file_hash}"

        # Check cache first
        cached_result = self.cache.get_json(cache_key)
        if cached_result:
            logger.info(f"Retrieved cached PDF processing result for {filename}")
            return cached_result

        try:
            # Validate file
            self._validate_pdf(file_data, filename)

            # Extract text from PDF
            text = await self._extract_text(file_data, filename)

            # Extract structured fields
            extracted_data = self.field_extractor.extract_fields(text, filename)

            # Prepare result
            result = {
                'success': True,
                'filename': filename,
                'file_hash': file_hash,
                'extracted_text': text,
                'parsed_fields': extracted_data,
                'processing_metadata': {
                    'processed_at': datetime.now().isoformat(),
                    'file_size': len(file_data),
                    'ocr_used': False,  # Will be updated if OCR is used
                    'confidence_threshold': self.config.get('field_extraction_confidence_threshold', 0.7)
                }
            }

            # Cache result
            cache_ttl = 24 * 3600  # 24 hours
            self.cache.set_json(cache_key, result, cache_ttl)

            logger.info(f"Successfully processed PDF: {filename}")
            return result

        except Exception as e:
            logger.error(f"PDF processing failed for {filename}: {str(e)}")
            return {
                'success': False,
                'filename': filename,
                'error': str(e),
                'processing_metadata': {
                    'processed_at': datetime.now().isoformat(),
                    'file_size': len(file_data)
                }
            }

    def _validate_pdf(self, file_data: bytes, filename: str):
        """Validate PDF file"""
        max_size = self.config.get('max_file_size_mb', 50) * 1024 * 1024

        if len(file_data) > max_size:
            raise PDFProcessingError(f"File too large: {len(file_data) / 1024 / 1024:.1f}MB (max: {max_size / 1024 / 1024}MB)")

        if not filename.lower().endswith('.pdf'):
            raise PDFProcessingError("File must be a PDF")

        # Check if it's actually a PDF
        if not file_data.startswith(b'%PDF'):
            raise PDFProcessingError("Invalid PDF file format")

    async def _extract_text(self, file_data: bytes, filename: str) -> str:
        """Extract text from PDF using PyMuPDF with OCR fallback"""
        try:
            # Try PyMuPDF first
            pdf_document = self.fitz.open(stream=file_data, filetype="pdf")
            text = ""

            for page_num in range(len(pdf_document)):
                page = pdf_document.load_page(page_num)
                page_text = page.get_text()
                text += page_text + "\n"

            pdf_document.close()

            # If we got substantial text, return it
            if len(text.strip()) > 100:
                logger.info(f"Successfully extracted text from PDF using PyMuPDF: {filename}")
                return text.strip()

            # If text is minimal, try OCR
            if self.ocr_available and self.config.get('ocr_enabled', True):
                logger.info(f"Minimal text found, attempting OCR for: {filename}")
                return await self._extract_text_ocr(file_data, filename)

            return text.strip()

        except Exception as e:
            logger.error(f"PyMuPDF extraction failed for {filename}: {str(e)}")

            # Try OCR as fallback
            if self.ocr_available and self.config.get('ocr_enabled', True):
                logger.info(f"Falling back to OCR for: {filename}")
                return await self._extract_text_ocr(file_data, filename)

            raise PDFProcessingError(f"Text extraction failed: {str(e)}")

    async def _extract_text_ocr(self, file_data: bytes, filename: str) -> str:
        """Extract text using OCR (Tesseract)"""
        try:
            # Convert PDF to images
            pdf_document = self.fitz.open(stream=file_data, filetype="pdf")
            text = ""

            for page_num in range(len(pdf_document)):
                page = pdf_document.load_page(page_num)

                # Convert page to image
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")

                # OCR the image
                image = self.Image.open(io.BytesIO(img_data))

                # Configure OCR
                ocr_config = '--oem 3 --psm 6'  # OCR Engine Mode 3, Page Segmentation Mode 6
                languages = '+'.join(self.config.get('ocr_languages', ['eng']))

                page_text = self.pytesseract.image_to_string(
                    image,
                    lang=languages,
                    config=ocr_config
                )

                text += page_text + "\n"

            pdf_document.close()

            logger.info(f"Successfully extracted text using OCR: {filename}")
            return text.strip()

        except Exception as e:
            logger.error(f"OCR extraction failed for {filename}: {str(e)}")
            raise PDFProcessingError(f"OCR extraction failed: {str(e)}")

    def get_supported_fields(self) -> List[str]:
        """Get list of supported extraction fields"""
        return self.config.get('supported_fields', [])

    def get_processing_stats(self) -> Dict[str, Any]:
        """Get PDF processing statistics"""
        return {
            'feature_enabled': is_feature_enabled('pdf_processing'),
            'config': self.config,
            'ocr_available': self.ocr_available,
            'supported_fields': self.get_supported_fields()
        }

# Global PDF processor instance
_pdf_processor: Optional[PDFProcessor] = None

def get_pdf_processor() -> PDFProcessor:
    """Get global PDF processor instance"""
    global _pdf_processor
    if _pdf_processor is None:
        _pdf_processor = PDFProcessor()
    return _pdf_processor

def get_pdf_service() -> PDFProcessor:
    """Alias for get_pdf_processor() for compatibility"""
    return get_pdf_processor()

async def process_resume_pdf(file_data: bytes, filename: str) -> Dict[str, Any]:
    """Convenience function to process a resume PDF"""
    if not is_feature_enabled('pdf_processing'):
        return {
            'success': False,
            'error': 'PDF processing feature is disabled'
        }

    processor = get_pdf_processor()
    return await processor.process_pdf(file_data, filename)