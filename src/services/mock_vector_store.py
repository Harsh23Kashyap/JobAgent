"""
Mock Vector Store for development when ChromaDB is unavailable.
This provides the same interface as the real VectorStore for testing and development.
"""

import logging
import json
import os
import time
from typing import List, Dict, Any, Optional
from datetime import datetime
import numpy as np

logger = logging.getLogger(__name__)

class MockVectorStore:
    """
    Mock vector store that simulates ChromaDB functionality using in-memory storage.
    Provides the same interface as VectorStore for development and testing.
    """

    def __init__(self, persist_directory: str = "./mock_chroma_db"):
        self.persist_directory = persist_directory
        self._resumes_data: Dict[str, Dict[str, Any]] = {}
        self._jobs_data: Dict[str, Dict[str, Any]] = {}

        # Performance tracking
        self._operations_count = 0
        self._total_query_time = 0.0

        os.makedirs(persist_directory, exist_ok=True)

        # Load existing data if available
        self._load_data()

        logger.info(f"Initialized MockVectorStore with {len(self._resumes_data)} resumes and {len(self._jobs_data)} jobs")

    def _load_data(self) -> None:
        """Load existing data from disk."""
        try:
            resumes_file = os.path.join(self.persist_directory, "resumes.json")
            jobs_file = os.path.join(self.persist_directory, "jobs.json")

            if os.path.exists(resumes_file):
                with open(resumes_file, 'r') as f:
                    self._resumes_data = json.load(f)

            if os.path.exists(jobs_file):
                with open(jobs_file, 'r') as f:
                    self._jobs_data = json.load(f)

        except Exception as e:
            logger.warning(f"Could not load existing data: {e}")

    def _save_data(self) -> None:
        """Save data to disk."""
        try:
            resumes_file = os.path.join(self.persist_directory, "resumes.json")
            jobs_file = os.path.join(self.persist_directory, "jobs.json")

            with open(resumes_file, 'w') as f:
                json.dump(self._resumes_data, f, indent=2)

            with open(jobs_file, 'w') as f:
                json.dump(self._jobs_data, f, indent=2)

        except Exception as e:
            logger.error(f"Failed to save data: {e}")

    def add_resume(self, resume_id: str, embedding: List[float],
                   metadata: Dict[str, Any], resume_data=None) -> bool:
        """Add a resume to the mock vector store."""
        try:
            self._resumes_data[resume_id] = {
                "id": resume_id,
                "embedding": embedding,
                "metadata": {
                    **metadata,
                    "type": "resume",
                    "added_at": datetime.now().isoformat(),
                    "embedding_dimension": len(embedding)
                }
            }

            if resume_data:
                self._resumes_data[resume_id]["metadata"]["full_data"] = resume_data.model_dump_json()

            self._save_data()
            logger.debug(f"Added resume {resume_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to add resume {resume_id}: {e}")
            return False

    def add_job(self, job_id: str, embedding: List[float],
                metadata: Dict[str, Any], job_data=None) -> bool:
        """Add a job to the mock vector store."""
        try:
            self._jobs_data[job_id] = {
                "id": job_id,
                "embedding": embedding,
                "metadata": {
                    **metadata,
                    "type": "job",
                    "added_at": datetime.now().isoformat(),
                    "embedding_dimension": len(embedding)
                }
            }

            if job_data:
                self._jobs_data[job_id]["metadata"]["full_data"] = job_data.model_dump_json()

            self._save_data()
            logger.debug(f"Added job {job_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to add job {job_id}: {e}")
            return False

    def _calculate_similarity(self, emb1: List[float], emb2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings."""
        vec1 = np.array(emb1)
        vec2 = np.array(emb2)

        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = dot_product / (norm1 * norm2)
        return max(0.0, min(1.0, (similarity + 1) / 2))

    def search_jobs(self, query_embedding: List[float], top_k: int = 10,
                    where: Optional[Dict[str, Any]] = None,
                    where_document: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Search for similar jobs."""
        start_time = time.time()

        try:
            # Calculate similarities
            results = []
            for job_id, job_data in self._jobs_data.items():
                # Apply metadata filters if specified
                if where and not self._matches_filter(job_data["metadata"], where):
                    continue

                similarity = self._calculate_similarity(query_embedding, job_data["embedding"])
                distance = 1.0 - similarity

                results.append({
                    'id': job_id,
                    'distance': distance,
                    'similarity': similarity,
                    'metadata': job_data["metadata"],
                    'type': 'job'
                })

            # Sort by similarity (highest first)
            results.sort(key=lambda x: x['similarity'], reverse=True)
            results = results[:top_k]

            query_time = time.time() - start_time
            self._operations_count += 1
            self._total_query_time += query_time

            return {
                'results': results,
                'query_time': query_time,
                'total_results': len(results),
                'result_type': 'job'
            }

        except Exception as e:
            logger.error(f"Failed to search jobs: {e}")
            return {"error": str(e), "results": []}

    def search_resumes(self, query_embedding: List[float], top_k: int = 10,
                       where: Optional[Dict[str, Any]] = None,
                       where_document: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Search for similar resumes."""
        start_time = time.time()

        try:
            # Calculate similarities
            results = []
            for resume_id, resume_data in self._resumes_data.items():
                # Apply metadata filters if specified
                if where and not self._matches_filter(resume_data["metadata"], where):
                    continue

                similarity = self._calculate_similarity(query_embedding, resume_data["embedding"])
                distance = 1.0 - similarity

                results.append({
                    'id': resume_id,
                    'distance': distance,
                    'similarity': similarity,
                    'metadata': resume_data["metadata"],
                    'type': 'resume'
                })

            # Sort by similarity (highest first)
            results.sort(key=lambda x: x['similarity'], reverse=True)
            results = results[:top_k]

            query_time = time.time() - start_time
            self._operations_count += 1
            self._total_query_time += query_time

            return {
                'results': results,
                'query_time': query_time,
                'total_results': len(results),
                'result_type': 'resume'
            }

        except Exception as e:
            logger.error(f"Failed to search resumes: {e}")
            return {"error": str(e), "results": []}

    def _matches_filter(self, metadata: Dict[str, Any], filter_criteria: Dict[str, Any]) -> bool:
        """Check if metadata matches filter criteria."""
        for key, expected_value in filter_criteria.items():
            if key not in metadata:
                return False

            actual_value = metadata[key]

            # Handle different filter types
            if isinstance(expected_value, dict):
                # Range queries like {"$gte": 5}
                for op, value in expected_value.items():
                    if op == "$gte" and actual_value < value:
                        return False
                    elif op == "$lte" and actual_value > value:
                        return False
                    elif op == "$gt" and actual_value <= value:
                        return False
                    elif op == "$lt" and actual_value >= value:
                        return False
            else:
                # Exact match
                if actual_value != expected_value:
                    return False

        return True

    def get_resume(self, resume_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific resume by ID."""
        if resume_id in self._resumes_data:
            return self._resumes_data[resume_id]
        return None

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific job by ID."""
        if job_id in self._jobs_data:
            return self._jobs_data[job_id]
        return None

    def update_resume(self, resume_id: str, embedding: Optional[List[float]] = None,
                      metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Update an existing resume entry."""
        if resume_id not in self._resumes_data:
            return False

        try:
            if embedding:
                self._resumes_data[resume_id]["embedding"] = embedding

            if metadata:
                self._resumes_data[resume_id]["metadata"].update(metadata)
                self._resumes_data[resume_id]["metadata"]["updated_at"] = datetime.now().isoformat()

            self._save_data()
            return True

        except Exception as e:
            logger.error(f"Failed to update resume {resume_id}: {e}")
            return False

    def update_job(self, job_id: str, embedding: Optional[List[float]] = None,
                   metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Update an existing job entry."""
        if job_id not in self._jobs_data:
            return False

        try:
            if embedding:
                self._jobs_data[job_id]["embedding"] = embedding

            if metadata:
                self._jobs_data[job_id]["metadata"].update(metadata)
                self._jobs_data[job_id]["metadata"]["updated_at"] = datetime.now().isoformat()

            self._save_data()
            return True

        except Exception as e:
            logger.error(f"Failed to update job {job_id}: {e}")
            return False

    def delete_resume(self, resume_id: str) -> bool:
        """Delete a resume from the vector store."""
        if resume_id in self._resumes_data:
            del self._resumes_data[resume_id]
            self._save_data()
            return True
        return False

    def delete_job(self, job_id: str) -> bool:
        """Delete a job from the vector store."""
        if job_id in self._jobs_data:
            del self._jobs_data[job_id]
            self._save_data()
            return True
        return False

    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store collections."""
        avg_query_time = (
            self._total_query_time / self._operations_count
            if self._operations_count > 0 else 0.0
        )

        return {
            'resumes_count': len(self._resumes_data),
            'jobs_count': len(self._jobs_data),
            'total_documents': len(self._resumes_data) + len(self._jobs_data),
            'total_operations': self._operations_count,
            'total_query_time': self._total_query_time,
            'average_query_time': avg_query_time,
            'persist_directory': self.persist_directory,
            'is_mock': True
        }

    def backup_collections(self, backup_path: str) -> bool:
        """Create a backup of the vector store data."""
        try:
            backup_data = {
                'created_at': datetime.now().isoformat(),
                'resumes': self._resumes_data,
                'jobs': self._jobs_data
            }

            with open(backup_path, 'w') as f:
                json.dump(backup_data, f, indent=2)

            logger.info(f"Backup saved to {backup_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            return False

    def restore_from_backup(self, backup_path: str) -> bool:
        """Restore vector store data from a backup."""
        try:
            with open(backup_path, 'r') as f:
                backup_data = json.load(f)

            self._resumes_data = backup_data.get('resumes', {})
            self._jobs_data = backup_data.get('jobs', {})

            self._save_data()
            logger.info(f"Restored from backup: {backup_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to restore from backup: {e}")
            return False

    def reset_collections(self) -> bool:
        """Reset (clear) all collections."""
        try:
            self._resumes_data = {}
            self._jobs_data = {}
            self._save_data()

            logger.warning("All collections have been reset (data deleted)")
            return True

        except Exception as e:
            logger.error(f"Failed to reset collections: {e}")
            return False


# Try to import real ChromaDB, fallback to mock
try:
    import chromadb
    from .vector_store import VectorStore
    logger.info("Using real ChromaDB VectorStore")
except Exception as e:
    logger.warning(f"Could not load ChromaDB ({e}), using mock vector store")
    VectorStore = MockVectorStore


if __name__ == "__main__":
    import tempfile
    import logging

    logging.basicConfig(level=logging.INFO)

    try:
        # Create temporary directory for testing
        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"🔧 Creating mock vector store in: {temp_dir}")

            # Initialize vector store
            vector_store = MockVectorStore(persist_directory=temp_dir)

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

            if job_results['results']:
                best_job = job_results['results'][0]
                print(f"  Best job match: {best_job['metadata']['title']} (similarity: {best_job['similarity']:.3f})")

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

            print("\n✅ All mock vector store tests completed successfully!")

    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()