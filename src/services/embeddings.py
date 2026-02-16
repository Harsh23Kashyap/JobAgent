"""
Embedding Service for Resume-Job Matching System

This module provides semantic text embedding capabilities using Sentence Transformers.
It converts resumes, job descriptions, and other text into dense vector representations
that enable semantic similarity matching beyond keyword-based approaches.

Key Features:
- Fast, local embedding generation (no external API calls)
- Batch processing for efficiency
- Model caching and optimization
- Support for different embedding models
- Performance monitoring and logging
"""

import logging
from typing import List, Union, Dict, Any, Optional
import numpy as np
from sentence_transformers import SentenceTransformer
import time
from pathlib import Path
import json

# Configure logging
logger = logging.getLogger(__name__)

class EmbeddingService:
    """
    High-performance embedding service using Sentence Transformers.

    Uses 'all-MiniLM-L6-v2' model by default:
    - 384-dimensional embeddings
    - ~100MB model size
    - Fast inference (~10ms per text)
    - Good balance of speed vs quality
    """

    def __init__(self,
                 model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
                 cache_dir: Optional[str] = None,
                 device: Optional[str] = None):
        """
        Initialize the embedding service.

        Args:
            model_name: Sentence transformer model name
            cache_dir: Directory to cache models (defaults to ~/.cache)
            device: Device to run model on ('cpu', 'cuda', 'mps')
        """
        self.model_name = model_name
        self.cache_dir = cache_dir
        self.device = device
        self._model: Optional[SentenceTransformer] = None
        self._model_info: Dict[str, Any] = {}

        # Performance tracking
        self._embedding_count = 0
        self._total_inference_time = 0.0

        logger.info(f"Initializing EmbeddingService with model: {model_name}")

    @property
    def model(self) -> SentenceTransformer:
        """Lazy loading of the transformer model."""
        if self._model is None:
            self._load_model()
        return self._model

    def _load_model(self) -> None:
        """Load the Sentence Transformer model."""
        try:
            start_time = time.time()
            logger.info(f"Loading model '{self.model_name}'...")

            # Load model with optional configurations
            kwargs = {}
            if self.cache_dir:
                kwargs['cache_folder'] = self.cache_dir
            if self.device:
                kwargs['device'] = self.device

            self._model = SentenceTransformer(self.model_name, **kwargs)

            # Store model information
            load_time = time.time() - start_time
            self._model_info = {
                'model_name': self.model_name,
                'max_seq_length': self._model.max_seq_length,
                'embedding_dimension': self._model.get_sentence_embedding_dimension(),
                'device': str(self._model.device),
                'load_time_seconds': load_time
            }

            logger.info(f"Model loaded successfully in {load_time:.2f}s")
            logger.info(f"Embedding dimension: {self._model_info['embedding_dimension']}")
            logger.info(f"Max sequence length: {self._model_info['max_seq_length']}")
            logger.info(f"Device: {self._model_info['device']}")

        except Exception as e:
            logger.error(f"Failed to load model '{self.model_name}': {str(e)}")
            raise RuntimeError(f"Could not load embedding model: {str(e)}")

    def embed(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Input text to embed

        Returns:
            List of floats representing the embedding vector

        Example:
            >>> service = EmbeddingService()
            >>> embedding = service.embed("Python developer with 5 years experience")
            >>> len(embedding)
            384
        """
        if not text or not text.strip():
            logger.warning("Empty text provided to embed()")
            # Return zero vector for empty text
            return [0.0] * self.get_embedding_dimension()

        start_time = time.time()

        try:
            # Generate embedding
            embedding = self.model.encode(text, convert_to_tensor=False)

            # Convert to list and ensure it's serializable
            embedding_list = embedding.tolist()

            # Update performance metrics
            inference_time = time.time() - start_time
            self._embedding_count += 1
            self._total_inference_time += inference_time

            logger.debug(f"Generated embedding for text (length: {len(text)}) in {inference_time:.4f}s")

            return embedding_list

        except Exception as e:
            logger.error(f"Failed to generate embedding for text: {str(e)}")
            raise RuntimeError(f"Embedding generation failed: {str(e)}")

    def embed_batch(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        Generate embeddings for multiple texts efficiently.

        Args:
            texts: List of input texts to embed
            batch_size: Number of texts to process in each batch

        Returns:
            List of embedding vectors (list of lists of floats)

        Example:
            >>> service = EmbeddingService()
            >>> texts = ["Python developer", "Java engineer", "Data scientist"]
            >>> embeddings = service.embed_batch(texts)
            >>> len(embeddings)
            3
        """
        if not texts:
            logger.warning("Empty text list provided to embed_batch()")
            return []

        # Filter out empty texts and track original indices
        filtered_texts = []
        original_indices = []
        for i, text in enumerate(texts):
            if text and text.strip():
                filtered_texts.append(text)
                original_indices.append(i)

        if not filtered_texts:
            logger.warning("No valid texts found in batch")
            # Return zero vectors for all texts
            zero_vector = [0.0] * self.get_embedding_dimension()
            return [zero_vector] * len(texts)

        start_time = time.time()

        try:
            logger.debug(f"Generating embeddings for {len(filtered_texts)} texts (batch_size: {batch_size})")

            # Generate embeddings in batches
            all_embeddings = []
            for i in range(0, len(filtered_texts), batch_size):
                batch_texts = filtered_texts[i:i + batch_size]
                batch_embeddings = self.model.encode(
                    batch_texts,
                    convert_to_tensor=False,
                    batch_size=batch_size,
                    show_progress_bar=False
                )
                all_embeddings.extend(batch_embeddings.tolist())

            # Create result list with proper ordering (including zero vectors for empty texts)
            result = []
            embedding_idx = 0
            zero_vector = [0.0] * self.get_embedding_dimension()

            for i in range(len(texts)):
                if i in original_indices:
                    result.append(all_embeddings[embedding_idx])
                    embedding_idx += 1
                else:
                    result.append(zero_vector)

            # Update performance metrics
            inference_time = time.time() - start_time
            self._embedding_count += len(texts)
            self._total_inference_time += inference_time

            logger.info(f"Generated {len(texts)} embeddings in {inference_time:.2f}s "
                       f"({len(texts)/inference_time:.1f} embeddings/sec)")

            return result

        except Exception as e:
            logger.error(f"Failed to generate batch embeddings: {str(e)}")
            raise RuntimeError(f"Batch embedding generation failed: {str(e)}")

    def calculate_similarity(self,
                           embedding1: List[float],
                           embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings.

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Cosine similarity score (0.0 to 1.0, higher is more similar)

        Example:
            >>> service = EmbeddingService()
            >>> emb1 = service.embed("Python developer")
            >>> emb2 = service.embed("Python programmer")
            >>> similarity = service.calculate_similarity(emb1, emb2)
            >>> similarity > 0.8  # Should be highly similar
            True
        """
        try:
            # Convert to numpy arrays for efficient computation
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)

            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)

            if norm1 == 0 or norm2 == 0:
                return 0.0

            similarity = dot_product / (norm1 * norm2)

            # Ensure result is in [0, 1] range (cosine similarity can be [-1, 1])
            similarity = max(0.0, min(1.0, (similarity + 1) / 2))

            return float(similarity)

        except Exception as e:
            logger.error(f"Failed to calculate similarity: {str(e)}")
            return 0.0

    def find_most_similar(self,
                         query_embedding: List[float],
                         candidate_embeddings: List[List[float]],
                         top_k: int = 5) -> List[tuple]:
        """
        Find most similar embeddings to a query embedding.

        Args:
            query_embedding: Query embedding vector
            candidate_embeddings: List of candidate embedding vectors
            top_k: Number of top similar embeddings to return

        Returns:
            List of (index, similarity_score) tuples, sorted by similarity (highest first)

        Example:
            >>> service = EmbeddingService()
            >>> query = service.embed("Python developer")
            >>> candidates = [service.embed(text) for text in ["Java dev", "Python programmer", "Designer"]]
            >>> results = service.find_most_similar(query, candidates, top_k=2)
            >>> results[0][1] > results[1][1]  # First result should have higher similarity
            True
        """
        if not candidate_embeddings:
            return []

        try:
            # Calculate similarities efficiently using numpy
            query_vec = np.array(query_embedding)
            candidate_matrix = np.array(candidate_embeddings)

            # Vectorized cosine similarity calculation
            dot_products = np.dot(candidate_matrix, query_vec)
            query_norm = np.linalg.norm(query_vec)
            candidate_norms = np.linalg.norm(candidate_matrix, axis=1)

            # Avoid division by zero
            valid_indices = (candidate_norms != 0) & (query_norm != 0)
            similarities = np.zeros(len(candidate_embeddings))

            if query_norm != 0:
                similarities[valid_indices] = dot_products[valid_indices] / (
                    candidate_norms[valid_indices] * query_norm
                )

            # Convert to [0, 1] range
            similarities = np.clip((similarities + 1) / 2, 0, 1)

            # Get top-k results
            top_indices = np.argsort(similarities)[::-1][:top_k]
            results = [(int(idx), float(similarities[idx])) for idx in top_indices]

            return results

        except Exception as e:
            logger.error(f"Failed to find most similar embeddings: {str(e)}")
            return []

    def get_embedding_dimension(self) -> int:
        """Get the dimensionality of embeddings produced by this model."""
        return self.model.get_sentence_embedding_dimension()

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the loaded model.

        Returns:
            Dictionary containing model metadata and performance stats
        """
        # Ensure model is loaded to get accurate info
        _ = self.model

        # Calculate performance statistics
        avg_inference_time = (
            self._total_inference_time / self._embedding_count
            if self._embedding_count > 0 else 0.0
        )

        return {
            **self._model_info,
            'embeddings_generated': self._embedding_count,
            'total_inference_time': self._total_inference_time,
            'average_inference_time': avg_inference_time,
            'embeddings_per_second': (
                self._embedding_count / self._total_inference_time
                if self._total_inference_time > 0 else 0.0
            )
        }

    def benchmark_performance(self,
                            sample_texts: Optional[List[str]] = None,
                            num_samples: int = 100) -> Dict[str, Any]:
        """
        Benchmark the embedding service performance.

        Args:
            sample_texts: Custom texts to benchmark with
            num_samples: Number of samples to benchmark if using default texts

        Returns:
            Dictionary containing benchmark results
        """
        if sample_texts is None:
            # Generate sample texts for benchmarking
            sample_texts = [
                f"This is sample text number {i} for benchmarking the embedding service performance."
                for i in range(num_samples)
            ]

        logger.info(f"Running performance benchmark with {len(sample_texts)} samples...")

        # Single embedding benchmark
        single_start = time.time()
        for text in sample_texts[:10]:  # Test with first 10 samples
            _ = self.embed(text)
        single_time = time.time() - single_start

        # Batch embedding benchmark
        batch_start = time.time()
        _ = self.embed_batch(sample_texts)
        batch_time = time.time() - batch_start

        # Similarity calculation benchmark
        emb1 = self.embed(sample_texts[0])
        emb2 = self.embed(sample_texts[1])
        similarity_start = time.time()
        for _ in range(1000):  # Test 1000 similarity calculations
            _ = self.calculate_similarity(emb1, emb2)
        similarity_time = time.time() - similarity_start

        results = {
            'single_embedding': {
                'total_time': single_time,
                'average_time': single_time / 10,
                'embeddings_per_second': 10 / single_time
            },
            'batch_embedding': {
                'total_time': batch_time,
                'average_time': batch_time / len(sample_texts),
                'embeddings_per_second': len(sample_texts) / batch_time,
                'batch_size': len(sample_texts)
            },
            'similarity_calculation': {
                'total_time': similarity_time,
                'average_time': similarity_time / 1000,
                'calculations_per_second': 1000 / similarity_time
            },
            'model_info': self.get_model_info()
        }

        logger.info(f"Benchmark completed:")
        logger.info(f"  Single embedding: {results['single_embedding']['embeddings_per_second']:.1f} emb/sec")
        logger.info(f"  Batch embedding: {results['batch_embedding']['embeddings_per_second']:.1f} emb/sec")
        logger.info(f"  Similarity calc: {results['similarity_calculation']['calculations_per_second']:.0f} calc/sec")

        return results

    def save_benchmark_results(self, results: Dict[str, Any], filepath: str) -> None:
        """Save benchmark results to a JSON file."""
        try:
            with open(filepath, 'w') as f:
                json.dump(results, f, indent=2)
            logger.info(f"Benchmark results saved to {filepath}")
        except Exception as e:
            logger.error(f"Failed to save benchmark results: {str(e)}")


# Factory function for easy service creation
def create_embedding_service(model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
                           **kwargs) -> EmbeddingService:
    """
    Factory function to create an EmbeddingService instance.

    Args:
        model_name: Sentence transformer model name
        **kwargs: Additional arguments for EmbeddingService

    Returns:
        Configured EmbeddingService instance
    """
    return EmbeddingService(model_name=model_name, **kwargs)


# Pre-configured service instances for common use cases
def create_fast_service() -> EmbeddingService:
    """Create a service optimized for speed (smaller model)."""
    return EmbeddingService(model_name="sentence-transformers/all-MiniLM-L6-v2")

def create_quality_service() -> EmbeddingService:
    """Create a service optimized for quality (larger model)."""
    return EmbeddingService(model_name="sentence-transformers/all-mpnet-base-v2")

def create_multilingual_service() -> EmbeddingService:
    """Create a service for multilingual text."""
    return EmbeddingService(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")


# Test and demonstration code
if __name__ == "__main__":
    import sys

    # Configure logging for testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    try:
        # Create embedding service
        print("🔧 Creating embedding service...")
        service = EmbeddingService()

        # Test single embedding
        print("\n📝 Testing single embedding...")
        text = "Senior Python developer with 5 years experience in machine learning"
        embedding = service.embed(text)
        print(f"Text: {text}")
        print(f"Embedding dimension: {len(embedding)}")
        print(f"First 5 values: {embedding[:5]}")

        # Test batch embedding
        print("\n📚 Testing batch embedding...")
        texts = [
            "Python developer with machine learning experience",
            "Java software engineer",
            "Data scientist specializing in NLP",
            "Frontend React developer",
            "DevOps engineer with AWS expertise"
        ]

        batch_embeddings = service.embed_batch(texts)
        print(f"Generated {len(batch_embeddings)} embeddings")

        # Test similarity calculation
        print("\n🔍 Testing similarity calculation...")
        emb1 = batch_embeddings[0]  # Python ML
        emb2 = batch_embeddings[2]  # Data scientist NLP
        emb3 = batch_embeddings[3]  # Frontend React

        sim_related = service.calculate_similarity(emb1, emb2)
        sim_unrelated = service.calculate_similarity(emb1, emb3)

        print(f"Python ML vs Data Scientist NLP similarity: {sim_related:.3f}")
        print(f"Python ML vs Frontend React similarity: {sim_unrelated:.3f}")
        print(f"Related pair is more similar: {sim_related > sim_unrelated}")

        # Test finding most similar
        print("\n🎯 Testing similarity search...")
        query_embedding = service.embed("Machine learning engineer")
        results = service.find_most_similar(query_embedding, batch_embeddings, top_k=3)

        print("Query: Machine learning engineer")
        print("Top 3 matches:")
        for idx, score in results:
            print(f"  {idx}: {texts[idx]} (similarity: {score:.3f})")

        # Display model info
        print("\n📊 Model Information:")
        model_info = service.get_model_info()
        for key, value in model_info.items():
            print(f"  {key}: {value}")

        # Run performance benchmark if requested
        if "--benchmark" in sys.argv:
            print("\n🚀 Running performance benchmark...")
            benchmark_results = service.benchmark_performance(num_samples=100)

            # Save results
            service.save_benchmark_results(
                benchmark_results,
                "embedding_benchmark_results.json"
            )

        print("\n✅ All tests completed successfully!")

    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        sys.exit(1)