"""
Vector Store Implementation using ChromaDB

This module provides a high-level interface for storing and retrieving
resume and job embeddings using ChromaDB as the vector database.

Features:
- Persistent local storage
- Separate collections for resumes and jobs
- Metadata filtering and search
- Performance optimization
- Backup and recovery capabilities
"""

import logging
from typing import List, Dict, Any, Optional, Tuple, Union
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
import json
import os
import time
from datetime import datetime
import uuid

from schemas import EnhancedResume, EnhancedJob

logger = logging.getLogger(__name__)

class VectorStore:
    """
    High-performance vector database using ChromaDB for semantic search.

    Manages separate collections for resumes and jobs with optimized
    storage, retrieval, and similarity search capabilities.
    """

    def __init__(self,
                 persist_directory: str = "./chroma_db",
                 collection_metadata: Optional[Dict[str, Any]] = None):
        """
        Initialize the vector store.

        Args:
            persist_directory: Directory to persist the database
            collection_metadata: Optional metadata for collections
        """
        self.persist_directory = persist_directory
        self.collection_metadata = collection_metadata or {}
        self._client: Optional[chromadb.Client] = None
        self._resumes_collection = None
        self._jobs_collection = None

        # Performance tracking
        self._operations_count = 0
        self._total_query_time = 0.0

        # Ensure persist directory exists
        os.makedirs(persist_directory, exist_ok=True)

        logger.info(f"Initializing VectorStore with persist_directory: {persist_directory}")

    @property
    def client(self) -> chromadb.Client:
        """Lazy initialization of ChromaDB client."""
        if self._client is None:
            self._initialize_client()
        return self._client

    def _initialize_client(self) -> None:
        """Initialize the ChromaDB client with optimized settings."""
        try:
            # Configure ChromaDB settings for optimal performance
            settings = Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory=self.persist_directory,
                anonymized_telemetry=False,  # Disable telemetry
                allow_reset=True
            )

            self._client = chromadb.Client(settings)
            logger.info("ChromaDB client initialized successfully")

            # Initialize collections
            self._initialize_collections()

        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB client: {str(e)}")
            raise RuntimeError(f"Could not initialize vector store: {str(e)}")

    def _initialize_collections(self) -> None:
        """Initialize or load existing collections for resumes and jobs."""
        try:
            # Resume collection
            self._resumes_collection = self.client.get_or_create_collection(
                name="resumes",
                metadata={
                    "description": "Resume embeddings and metadata",
                    "created_at": datetime.now().isoformat(),
                    **self.collection_metadata
                }
            )

            # Jobs collection
            self._jobs_collection = self.client.get_or_create_collection(
                name="jobs",
                metadata={
                    "description": "Job posting embeddings and metadata",
                    "created_at": datetime.now().isoformat(),
                    **self.collection_metadata
                }
            )

            logger.info("Collections initialized:")
            logger.info(f"  Resumes: {self._resumes_collection.count()} entries")
            logger.info(f"  Jobs: {self._jobs_collection.count()} entries")

        except Exception as e:
            logger.error(f"Failed to initialize collections: {str(e)}")
            raise RuntimeError(f"Could not initialize collections: {str(e)}")

    def add_resume(self,
                   resume_id: str,
                   embedding: List[float],
                   metadata: Dict[str, Any],
                   resume_data: Optional[EnhancedResume] = None) -> bool:
        """
        Add a resume embedding to the vector store.

        Args:
            resume_id: Unique identifier for the resume
            embedding: Vector embedding of the resume
            metadata: Searchable metadata about the resume
            resume_data: Optional full resume data for storage

        Returns:
            True if successful, False otherwise
        """
        try:
            start_time = time.time()

            # Prepare metadata for storage
            storage_metadata = {
                **metadata,
                "type": "resume",
                "added_at": datetime.now().isoformat(),
                "embedding_dimension": len(embedding)
            }

            # Add full resume data if provided
            if resume_data:
                storage_metadata["full_data"] = resume_data.model_dump_json()

            # Add to collection
            self._resumes_collection.add(
                ids=[resume_id],
                embeddings=[embedding],
                metadatas=[storage_metadata]
            )

            # Update performance metrics
            operation_time = time.time() - start_time
            self._operations_count += 1
            self._total_query_time += operation_time

            logger.debug(f"Added resume {resume_id} in {operation_time:.4f}s")
            return True

        except Exception as e:
            logger.error(f"Failed to add resume {resume_id}: {str(e)}")
            return False

    def add_job(self,
                job_id: str,
                embedding: List[float],
                metadata: Dict[str, Any],
                job_data: Optional[EnhancedJob] = None) -> bool:
        """
        Add a job embedding to the vector store.

        Args:
            job_id: Unique identifier for the job
            embedding: Vector embedding of the job
            metadata: Searchable metadata about the job
            job_data: Optional full job data for storage

        Returns:
            True if successful, False otherwise
        """
        try:
            start_time = time.time()

            # Prepare metadata for storage
            storage_metadata = {
                **metadata,
                "type": "job",
                "added_at": datetime.now().isoformat(),
                "embedding_dimension": len(embedding)
            }

            # Add full job data if provided
            if job_data:
                storage_metadata["full_data"] = job_data.model_dump_json()

            # Add to collection
            self._jobs_collection.add(
                ids=[job_id],
                embeddings=[embedding],
                metadatas=[storage_metadata]
            )

            # Update performance metrics
            operation_time = time.time() - start_time
            self._operations_count += 1
            self._total_query_time += operation_time

            logger.debug(f"Added job {job_id} in {operation_time:.4f}s")
            return True

        except Exception as e:
            logger.error(f"Failed to add job {job_id}: {str(e)}")
            return False

    def search_jobs(self,
                    query_embedding: List[float],
                    top_k: int = 10,
                    where: Optional[Dict[str, Any]] = None,
                    where_document: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Search for similar jobs using vector similarity.

        Args:
            query_embedding: Query vector to search with
            top_k: Number of top results to return
            where: Metadata filters (e.g., {"location": "San Francisco"})
            where_document: Document content filters

        Returns:
            Dictionary containing search results and metadata
        """
        try:
            start_time = time.time()

            # Perform similarity search
            results = self._jobs_collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where,
                where_document=where_document
            )

            # Update performance metrics
            query_time = time.time() - start_time
            self._operations_count += 1
            self._total_query_time += query_time

            logger.debug(f"Job search completed in {query_time:.4f}s, found {len(results['ids'][0])} results")

            return self._format_search_results(results, "job", query_time)

        except Exception as e:
            logger.error(f"Failed to search jobs: {str(e)}")
            return {"error": str(e), "results": []}

    def search_resumes(self,
                      query_embedding: List[float],
                      top_k: int = 10,
                      where: Optional[Dict[str, Any]] = None,
                      where_document: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Search for similar resumes using vector similarity.

        Args:
            query_embedding: Query vector to search with
            top_k: Number of top results to return
            where: Metadata filters (e.g., {"years_experience": {"$gte": 5}})
            where_document: Document content filters

        Returns:
            Dictionary containing search results and metadata
        """
        try:
            start_time = time.time()

            # Perform similarity search
            results = self._resumes_collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where,
                where_document=where_document
            )

            # Update performance metrics
            query_time = time.time() - start_time
            self._operations_count += 1
            self._total_query_time += query_time

            logger.debug(f"Resume search completed in {query_time:.4f}s, found {len(results['ids'][0])} results")

            return self._format_search_results(results, "resume", query_time)

        except Exception as e:
            logger.error(f"Failed to search resumes: {str(e)}")
            return {"error": str(e), "results": []}

    def _format_search_results(self,
                             raw_results: Dict[str, Any],
                             result_type: str,
                             query_time: float) -> Dict[str, Any]:
        """
        Format search results into a standardized structure.

        Args:
            raw_results: Raw results from ChromaDB
            result_type: Type of results ("job" or "resume")
            query_time: Time taken for the query

        Returns:
            Formatted results dictionary
        """
        formatted_results = []

        if raw_results['ids'] and len(raw_results['ids'][0]) > 0:
            for i in range(len(raw_results['ids'][0])):
                result_item = {
                    'id': raw_results['ids'][0][i],
                    'distance': float(raw_results['distances'][0][i]),
                    'similarity': 1.0 - float(raw_results['distances'][0][i]),  # Convert distance to similarity
                    'metadata': raw_results['metadatas'][0][i],
                    'type': result_type
                }

                # Add full data if available
                if 'full_data' in result_item['metadata']:
                    try:
                        result_item['full_data'] = json.loads(result_item['metadata']['full_data'])
                    except:
                        pass

                formatted_results.append(result_item)

        return {
            'results': formatted_results,
            'query_time': query_time,
            'total_results': len(formatted_results),
            'result_type': result_type
        }

    def get_resume(self, resume_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific resume by ID.

        Args:
            resume_id: The resume ID to retrieve

        Returns:
            Resume data dictionary or None if not found
        """
        try:
            results = self._resumes_collection.get(
                ids=[resume_id],
                include=['metadatas', 'embeddings']
            )

            if results['ids']:
                return {
                    'id': results['ids'][0],
                    'metadata': results['metadatas'][0],
                    'embedding': results['embeddings'][0] if results['embeddings'] else None
                }

            return None

        except Exception as e:
            logger.error(f"Failed to get resume {resume_id}: {str(e)}")
            return None

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific job by ID.

        Args:
            job_id: The job ID to retrieve

        Returns:
            Job data dictionary or None if not found
        """
        try:
            results = self._jobs_collection.get(
                ids=[job_id],
                include=['metadatas', 'embeddings']
            )

            if results['ids']:
                return {
                    'id': results['ids'][0],
                    'metadata': results['metadatas'][0],
                    'embedding': results['embeddings'][0] if results['embeddings'] else None
                }

            return None

        except Exception as e:
            logger.error(f"Failed to get job {job_id}: {str(e)}")
            return None

    def update_resume(self,
                     resume_id: str,
                     embedding: Optional[List[float]] = None,
                     metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Update an existing resume entry.

        Args:
            resume_id: Resume ID to update
            embedding: New embedding (optional)
            metadata: New metadata (optional)

        Returns:
            True if successful, False otherwise
        """
        try:
            # Get existing entry
            existing = self.get_resume(resume_id)
            if not existing:
                logger.warning(f"Resume {resume_id} not found for update")
                return False

            # Prepare update data
            update_data = {"ids": [resume_id]}

            if embedding:
                update_data["embeddings"] = [embedding]

            if metadata:
                updated_metadata = {**existing['metadata'], **metadata}
                updated_metadata["updated_at"] = datetime.now().isoformat()
                update_data["metadatas"] = [updated_metadata]

            # Update in collection
            self._resumes_collection.update(**update_data)

            logger.debug(f"Updated resume {resume_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to update resume {resume_id}: {str(e)}")
            return False

    def update_job(self,
                   job_id: str,
                   embedding: Optional[List[float]] = None,
                   metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Update an existing job entry.

        Args:
            job_id: Job ID to update
            embedding: New embedding (optional)
            metadata: New metadata (optional)

        Returns:
            True if successful, False otherwise
        """
        try:
            # Get existing entry
            existing = self.get_job(job_id)
            if not existing:
                logger.warning(f"Job {job_id} not found for update")
                return False

            # Prepare update data
            update_data = {"ids": [job_id]}

            if embedding:
                update_data["embeddings"] = [embedding]

            if metadata:
                updated_metadata = {**existing['metadata'], **metadata}
                updated_metadata["updated_at"] = datetime.now().isoformat()
                update_data["metadatas"] = [updated_metadata]

            # Update in collection
            self._jobs_collection.update(**update_data)

            logger.debug(f"Updated job {job_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to update job {job_id}: {str(e)}")
            return False

    def delete_resume(self, resume_id: str) -> bool:
        """Delete a resume from the vector store."""
        try:
            self._resumes_collection.delete(ids=[resume_id])
            logger.debug(f"Deleted resume {resume_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete resume {resume_id}: {str(e)}")
            return False

    def delete_job(self, job_id: str) -> bool:
        """Delete a job from the vector store."""
        try:
            self._jobs_collection.delete(ids=[job_id])
            logger.debug(f"Deleted job {job_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete job {job_id}: {str(e)}")
            return False

    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector store collections.

        Returns:
            Dictionary containing collection statistics
        """
        try:
            resumes_count = self._resumes_collection.count()
            jobs_count = self._jobs_collection.count()

            avg_query_time = (
                self._total_query_time / self._operations_count
                if self._operations_count > 0 else 0.0
            )

            return {
                'resumes_count': resumes_count,
                'jobs_count': jobs_count,
                'total_documents': resumes_count + jobs_count,
                'total_operations': self._operations_count,
                'total_query_time': self._total_query_time,
                'average_query_time': avg_query_time,
                'persist_directory': self.persist_directory
            }

        except Exception as e:
            logger.error(f"Failed to get collection stats: {str(e)}")
            return {'error': str(e)}

    def backup_collections(self, backup_path: str) -> bool:
        """
        Create a backup of the vector store data.

        Args:
            backup_path: Path to save the backup

        Returns:
            True if successful, False otherwise
        """
        try:
            backup_data = {
                'created_at': datetime.now().isoformat(),
                'collections': {}
            }

            # Backup resumes
            resumes_data = self._resumes_collection.get(
                include=['metadatas', 'embeddings', 'documents']
            )
            backup_data['collections']['resumes'] = resumes_data

            # Backup jobs
            jobs_data = self._jobs_collection.get(
                include=['metadatas', 'embeddings', 'documents']
            )
            backup_data['collections']['jobs'] = jobs_data

            # Save to file
            with open(backup_path, 'w') as f:
                json.dump(backup_data, f, indent=2)

            logger.info(f"Backup saved to {backup_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to create backup: {str(e)}")
            return False

    def restore_from_backup(self, backup_path: str) -> bool:
        """
        Restore vector store data from a backup.

        Args:
            backup_path: Path to the backup file

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(backup_path, 'r') as f:
                backup_data = json.load(f)

            # Clear existing collections
            self.client.delete_collection("resumes")
            self.client.delete_collection("jobs")

            # Recreate collections
            self._initialize_collections()

            # Restore resumes
            resumes_data = backup_data['collections']['resumes']
            if resumes_data['ids']:
                self._resumes_collection.add(
                    ids=resumes_data['ids'],
                    embeddings=resumes_data['embeddings'],
                    metadatas=resumes_data['metadatas']
                )

            # Restore jobs
            jobs_data = backup_data['collections']['jobs']
            if jobs_data['ids']:
                self._jobs_collection.add(
                    ids=jobs_data['ids'],
                    embeddings=jobs_data['embeddings'],
                    metadatas=jobs_data['metadatas']
                )

            logger.info(f"Restored from backup: {backup_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to restore from backup: {str(e)}")
            return False

    def reset_collections(self) -> bool:
        """
        Reset (clear) all collections.

        WARNING: This will delete all stored data!

        Returns:
            True if successful, False otherwise
        """
        try:
            # Delete existing collections
            self.client.delete_collection("resumes")
            self.client.delete_collection("jobs")

            # Recreate empty collections
            self._initialize_collections()

            logger.warning("All collections have been reset (data deleted)")
            return True

        except Exception as e:
            logger.error(f"Failed to reset collections: {str(e)}")
            return False


# Test and demonstration code
if __name__ == "__main__":
    import sys
    import tempfile

    # Configure logging for testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    try:
        # Create temporary directory for testing
        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"🔧 Creating vector store in: {temp_dir}")

            # Initialize vector store
            vector_store = VectorStore(persist_directory=temp_dir)

            # Test data
            resume_embedding = [0.1] * 384  # Mock 384-dimensional embedding
            job_embedding = [0.2] * 384

            resume_metadata = {
                "name": "Alice Johnson",
                "location": "San Francisco",
                "years_experience": 5,
                "skills": "Python,Machine Learning,AWS"
            }

            job_metadata = {
                "title": "Senior ML Engineer",
                "company": "TechCorp",
                "location": "San Francisco",
                "required_experience": 4
            }

            # Test adding data
            print("\n📝 Testing data addition...")
            resume_success = vector_store.add_resume("res_001", resume_embedding, resume_metadata)
            job_success = vector_store.add_job("job_001", job_embedding, job_metadata)

            print(f"Resume added: {'✅' if resume_success else '❌'}")
            print(f"Job added: {'✅' if job_success else '❌'}")

            # Test searching
            print("\n🔍 Testing search functionality...")
            query_embedding = [0.15] * 384  # Something between resume and job embeddings

            job_results = vector_store.search_jobs(query_embedding, top_k=5)
            resume_results = vector_store.search_resumes(query_embedding, top_k=5)

            print(f"Job search results: {len(job_results['results'])}")
            print(f"Resume search results: {len(resume_results['results'])}")

            # Test retrieval
            print("\n📊 Testing data retrieval...")
            retrieved_resume = vector_store.get_resume("res_001")
            retrieved_job = vector_store.get_job("job_001")

            print(f"Resume retrieved: {'✅' if retrieved_resume else '❌'}")
            print(f"Job retrieved: {'✅' if retrieved_job else '❌'}")

            # Test statistics
            print("\n📈 Collection statistics:")
            stats = vector_store.get_collection_stats()
            for key, value in stats.items():
                print(f"  {key}: {value}")

            # Test backup if requested
            if "--backup" in sys.argv:
                print("\n💾 Testing backup functionality...")
                backup_path = os.path.join(temp_dir, "backup.json")
                backup_success = vector_store.backup_collections(backup_path)
                print(f"Backup created: {'✅' if backup_success else '❌'}")

        print("\n✅ All tests completed successfully!")

    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        sys.exit(1)