"""
Basic Data Manager for Resume Matcher System

This module provides a simple data management interface for storing and retrieving
resumes and jobs. In a production system, this would interface with a proper database.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import json
import os
from pathlib import Path

from src.data.models import ResumeModel, JobModel
from src.utils.logger import get_logger

logger = get_logger(__name__, "data")

class DataManager:
    """Simple file-based data manager for demonstration purposes"""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)

        # Initialize storage directories
        (self.data_dir / "resumes").mkdir(exist_ok=True)
        (self.data_dir / "jobs").mkdir(exist_ok=True)

        # In-memory storage for demo
        self._resumes: Dict[str, ResumeModel] = {}
        self._jobs: Dict[str, JobModel] = {}

        # Load existing data
        self._load_existing_data()

    def _load_existing_data(self):
        """Load existing data from files"""
        try:
            # Load resumes
            resume_files = list((self.data_dir / "resumes").glob("*.json"))
            for file in resume_files:
                try:
                    with open(file, 'r') as f:
                        data = json.load(f)
                    resume = ResumeModel(**data)
                    self._resumes[resume.resume_id] = resume
                except Exception as e:
                    logger.warning(f"Failed to load resume from {file}: {str(e)}")

            # Load jobs
            job_files = list((self.data_dir / "jobs").glob("*.json"))
            for file in job_files:
                try:
                    with open(file, 'r') as f:
                        data = json.load(f)
                    job = JobModel(**data)
                    self._jobs[job.job_id] = job
                except Exception as e:
                    logger.warning(f"Failed to load job from {file}: {str(e)}")

            logger.info(f"Loaded {len(self._resumes)} resumes and {len(self._jobs)} jobs")

        except Exception as e:
            logger.error(f"Failed to load existing data: {str(e)}")

    # Resume methods
    def create_resume(self, resume: ResumeModel) -> bool:
        """Create a new resume"""
        try:
            self._resumes[resume.resume_id] = resume
            self._save_resume(resume)
            logger.info(f"Created resume: {resume.resume_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create resume: {str(e)}")
            return False

    def get_resume(self, resume_id: str) -> Optional[ResumeModel]:
        """Get a resume by ID"""
        return self._resumes.get(resume_id)

    def update_resume(self, resume: ResumeModel) -> bool:
        """Update an existing resume"""
        try:
            if resume.resume_id not in self._resumes:
                return False

            self._resumes[resume.resume_id] = resume
            self._save_resume(resume)
            logger.info(f"Updated resume: {resume.resume_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to update resume: {str(e)}")
            return False

    def delete_resume(self, resume_id: str) -> bool:
        """Delete a resume"""
        try:
            if resume_id not in self._resumes:
                return False

            del self._resumes[resume_id]

            # Remove file
            file_path = self.data_dir / "resumes" / f"{resume_id}.json"
            if file_path.exists():
                file_path.unlink()

            logger.info(f"Deleted resume: {resume_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete resume: {str(e)}")
            return False

    def list_resumes(self, limit: int = 100, offset: int = 0) -> List[ResumeModel]:
        """List all resumes with pagination"""
        resumes = list(self._resumes.values())
        return resumes[offset:offset + limit]

    # Job methods
    def create_job(self, job: JobModel) -> bool:
        """Create a new job"""
        try:
            self._jobs[job.job_id] = job
            self._save_job(job)
            logger.info(f"Created job: {job.job_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create job: {str(e)}")
            return False

    def get_job(self, job_id: str) -> Optional[JobModel]:
        """Get a job by ID"""
        return self._jobs.get(job_id)

    def update_job(self, job: JobModel) -> bool:
        """Update an existing job"""
        try:
            if job.job_id not in self._jobs:
                return False

            self._jobs[job.job_id] = job
            self._save_job(job)
            logger.info(f"Updated job: {job.job_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to update job: {str(e)}")
            return False

    def delete_job(self, job_id: str) -> bool:
        """Delete a job"""
        try:
            if job_id not in self._jobs:
                return False

            del self._jobs[job_id]

            # Remove file
            file_path = self.data_dir / "jobs" / f"{job_id}.json"
            if file_path.exists():
                file_path.unlink()

            logger.info(f"Deleted job: {job_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete job: {str(e)}")
            return False

    def list_jobs(self, limit: int = 100, offset: int = 0) -> List[JobModel]:
        """List all jobs with pagination"""
        jobs = list(self._jobs.values())
        return jobs[offset:offset + limit]

    # Search methods
    def search_resumes(self, query: Dict[str, Any]) -> List[ResumeModel]:
        """Search resumes by criteria (simplified implementation)"""
        results = []
        for resume in self._resumes.values():
            # Simple text search for demonstration
            if self._matches_query(resume, query):
                results.append(resume)
        return results

    def search_jobs(self, query: Dict[str, Any]) -> List[JobModel]:
        """Search jobs by criteria (simplified implementation)"""
        results = []
        for job in self._jobs.values():
            # Simple text search for demonstration
            if self._matches_query(job, query):
                results.append(job)
        return results

    # Statistics methods
    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        return {
            'total_resumes': len(self._resumes),
            'total_jobs': len(self._jobs),
            'data_dir': str(self.data_dir),
            'last_updated': datetime.now().isoformat()
        }

    # Private helper methods
    def _save_resume(self, resume: ResumeModel):
        """Save resume to file"""
        file_path = self.data_dir / "resumes" / f"{resume.resume_id}.json"

        # Convert to dict, handling datetime serialization
        data = resume.dict() if hasattr(resume, 'dict') else resume.__dict__
        self._serialize_datetime_fields(data)

        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)

    def _save_job(self, job: JobModel):
        """Save job to file"""
        file_path = self.data_dir / "jobs" / f"{job.job_id}.json"

        # Convert to dict, handling datetime serialization
        data = job.dict() if hasattr(job, 'dict') else job.__dict__
        self._serialize_datetime_fields(data)

        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)

    def _serialize_datetime_fields(self, data: Dict[str, Any]):
        """Convert datetime objects to ISO strings for JSON serialization"""
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
            elif isinstance(value, dict):
                self._serialize_datetime_fields(value)

    def _matches_query(self, item: Any, query: Dict[str, Any]) -> bool:
        """Simple query matching for demonstration"""
        # In a real implementation, this would be more sophisticated
        if not query:
            return True

        item_dict = item.dict() if hasattr(item, 'dict') else item.__dict__

        for field, search_value in query.items():
            if field in item_dict:
                item_value = item_dict[field]
                if isinstance(item_value, str) and isinstance(search_value, str):
                    if search_value.lower() not in item_value.lower():
                        return False
                elif item_value != search_value:
                    return False

        return True