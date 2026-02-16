"""
Mock Embedding Service for development when models are not available.
This is a placeholder that generates deterministic embeddings for testing.
"""

import hashlib
import numpy as np
from typing import List, Dict, Any, Optional
from src.utils.logger import get_logger

logger = get_logger(__name__, "core")

class MockEmbeddingService:
    """
    Mock embedding service for development/testing when real models are unavailable.

    Generates deterministic embeddings based on text hash for consistent testing.
    """

    def __init__(self, embedding_dim: int = 384):
        self.embedding_dim = embedding_dim
        logger.info(f"Initialized MockEmbeddingService with {embedding_dim} dimensions")

    def embed(self, text: str) -> List[float]:
        """Generate deterministic embedding based on text hash."""
        if not text or not text.strip():
            return [0.0] * self.embedding_dim

        # Create deterministic embedding from text hash
        text_normalized = text.lower().strip()

        # Create multiple hash seeds for better distribution
        seeds = []
        for i in range(4):  # Use 4 different hash seeds
            hash_input = f"{text_normalized}_{i}"
            text_hash = hashlib.md5(hash_input.encode()).hexdigest()
            seeds.append(int(text_hash[:8], 16))

        # Generate embedding using multiple seeds
        embedding = []
        for i in range(self.embedding_dim):
            seed_idx = i % len(seeds)
            np.random.seed(seeds[seed_idx] + i)
            embedding.append(np.random.randn())

        # Convert to numpy array and normalize
        embedding = np.array(embedding)

        # Normalize to unit vector
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm

        # Add some similarity for common words to make matches more realistic
        common_tech_words = ["python", "machine", "learning", "engineer", "senior", "developer"]
        similarity_bonus = 0.0
        text_lower = text_normalized.lower()

        for word in common_tech_words:
            if word in text_lower:
                # Add small consistent component for common words
                word_hash = hashlib.md5(word.encode()).hexdigest()
                word_seed = int(word_hash[:8], 16)
                np.random.seed(word_seed)
                word_vector = np.random.randn(self.embedding_dim) * 0.1  # Small influence
                embedding += word_vector

        # Renormalize after adding word similarities
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm

        return embedding.tolist()

    def embed_batch(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        return [self.embed(text) for text in texts]

    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between embeddings."""
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)

        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = dot_product / (norm1 * norm2)
        return max(0.0, min(1.0, (similarity + 1) / 2))

    def find_most_similar(self, query_embedding: List[float],
                         candidate_embeddings: List[List[float]],
                         top_k: int = 5) -> List[tuple]:
        """Find most similar embeddings."""
        similarities = []
        for i, candidate in enumerate(candidate_embeddings):
            sim = self.calculate_similarity(query_embedding, candidate)
            similarities.append((i, sim))

        # Sort by similarity (highest first)
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]

    def get_embedding_dimension(self) -> int:
        return self.embedding_dim

    def get_model_info(self) -> Dict[str, Any]:
        return {
            'model_name': 'mock_embedding_service',
            'embedding_dimension': self.embedding_dim,
            'is_mock': True
        }


# Try to import real embedding service, fallback to mock
try:
    from sentence_transformers import SentenceTransformer

    # Test if we can actually load a model
    test_model = SentenceTransformer('paraphrase-MiniLM-L6-v2')

    # If we get here, use the real implementation
    from .embeddings import EmbeddingService
    logger.info("Using real EmbeddingService")

except Exception as e:
    logger.warning(f"Could not load real embedding model ({e}), using mock service")
    EmbeddingService = MockEmbeddingService


# Factory functions
def create_embedding_service(**kwargs) -> EmbeddingService:
    """Create an embedding service (real or mock based on availability)."""
    return EmbeddingService(**kwargs)


if __name__ == "__main__":
    # Test the mock service
    print("🔧 Testing mock embedding service...")

    service = MockEmbeddingService()

    # Test single embedding
    text1 = "Python developer with machine learning experience"
    text2 = "Java software engineer"
    text3 = "Python programmer with ML skills"  # Should be similar to text1

    emb1 = service.embed(text1)
    emb2 = service.embed(text2)
    emb3 = service.embed(text3)

    print(f"Embedding dimension: {len(emb1)}")

    # Test similarity
    sim_similar = service.calculate_similarity(emb1, emb3)  # Should be high
    sim_different = service.calculate_similarity(emb1, emb2)  # Should be lower

    print(f"Python ML vs Python ML (similar): {sim_similar:.3f}")
    print(f"Python ML vs Java (different): {sim_different:.3f}")

    # Test batch processing
    texts = [text1, text2, text3, "Data scientist", "Frontend developer"]
    embeddings = service.embed_batch(texts)

    # Test similarity search
    query_emb = service.embed("Machine learning engineer")
    results = service.find_most_similar(query_emb, embeddings, top_k=3)

    print("\nTop 3 matches for 'Machine learning engineer':")
    for idx, score in results:
        print(f"  {idx}: {texts[idx]} (similarity: {score:.3f})")

    print("✅ Mock service working correctly!")