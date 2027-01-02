"""Embedding Engine — generates vector embeddings for semantic memory.

Uses a local hash-based embedding approach for zero-dependency operation.
Designed to be swappable with real embedding models (OpenAI, HuggingFace, etc.).
"""

import hashlib
import re
import math
from collections import Counter

class EmbeddingEngine:
    """Generates embeddings for text using a deterministic hash-based approach."""

    def __init__(self, dimensions: int = 384):
        self.dimensions = dimensions
        # Common English stop words for better embedding quality
        self.stop_words = set("""
            a an the and or but in on at to for of with as by is are was were be been being
            this that these those it its i you he she they we his her their our your my
            have has had do does did will would can could should may might must not no
            from into about over under between within without through during before after
            above below up down out off again further then once here there when where why how
            what which who whom whose
        """.split())

    def embed(self, text: str) -> list:
        """Generate a vector embedding for a text."""
        # Tokenize and normalize
        words = re.findall(r'\w+', text.lower())
        words = [w for w in words if w not in self.stop_words and len(w) > 1]

        if not words:
            return [0.0] * self.dimensions

        # Build feature vector using word hashes
        vector = [0.0] * self.dimensions

        for word in words:
            # Hash word to a dimension
            word_hash = int(hashlib.md5(word.encode()).hexdigest(), 16)
            dim = word_hash % self.dimensions
            # Use a secondary hash for sign
            sign_hash = int(hashlib.md5(f"sign:{word}".encode()).hexdigest(), 16)
            sign = 1.0 if sign_hash % 2 == 0 else -1.0
            vector[dim] += sign * 1.0

        # Also add bigram features for better semantic matching
        for i in range(len(words) - 1):
            bigram = f"{words[i]}_{words[i+1]}"
            bigram_hash = int(hashlib.md5(bigram.encode()).hexdigest(), 16)
            dim = bigram_hash % self.dimensions
            sign_hash = int(hashlib.md5(f"sign:{bigram}".encode()).hexdigest(), 16)
            sign = 1.0 if sign_hash % 2 == 0 else -1.0
            vector[dim] += sign * 0.5

        # Normalize the vector
        norm = math.sqrt(sum(v * v for v in vector))
        if norm > 0:
            vector = [v / norm for v in vector]

        return vector

    def cosine_similarity(self, vec_a: list, vec_b: list) -> float:
        """Calculate cosine similarity between two vectors."""
        if len(vec_a) != len(vec_b):
            return 0.0
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def embed_texts(self, texts: list) -> list:
        """Generate embeddings for multiple texts."""
        return [self.embed(text) for text in texts]

    def similarity(self, text_a: str, text_b: str) -> float:
        """Calculate similarity between two texts."""
        vec_a = self.embed(text_a)
        vec_b = self.embed(text_b)
        return self.cosine_similarity(vec_a, vec_b)
