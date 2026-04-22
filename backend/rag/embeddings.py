# backend/rag/embeddings.py
# ============================================================
# Embeddings Module using Ollama (local, no SSL issues!)
# Converts text into vectors that capture meaning
# Ollama runs locally - no internet needed after setup
# ============================================================

import numpy as np
import requests
import logging

logger = logging.getLogger(__name__)


class EmbeddingsModel:
    """
    Converts text → vectors using Ollama local model.
    
    Why Ollama instead of sentence-transformers?
      → Runs 100% locally (no SSL issues)
      → No internet needed after model download
      → No API costs
      → Works on company network
    
    Model: nomic-embed-text
      → 768 dimensions per vector
      → Great for semantic similarity
      → Fast on local machine
    """

    _model_verified = False

    def __init__(
        self,
        model_name  = "nomic-embed-text:v1.5",
        ollama_url  = "http://localhost:11434"
    ):
        self.model_name = model_name
        self.ollama_url = ollama_url
        self.dimensions = 768  # nomic-embed-text produces 768-dim vectors

        # Verify Ollama is running
        if not EmbeddingsModel._model_verified:
            self._verify_ollama()
            EmbeddingsModel._model_verified = True

    def _verify_ollama(self):
        """
        Check if Ollama server is running and model is available.
        """
        try:
            response = requests.get(
                f"{self.ollama_url}/api/tags",
                timeout=5
            )
            response.raise_for_status()

            # Check if our model is in the list
            models = [m["name"] for m in response.json().get("models", [])]
            model_available = any(
                self.model_name in m for m in models
            )

            if model_available:
                print(f"✅ Ollama running! Model '{self.model_name}' ready!")
            else:
                print(f"⚠️  Ollama running but '{self.model_name}' not found!")
                print(f"   Run: ollama pull {self.model_name}")
                print(f"   Available models: {models}")

        except requests.exceptions.ConnectionError:
            raise Exception(
                "❌ Ollama is not running!\n"
                "→ Open a terminal and run: ollama serve\n"
                "→ Then try again"
            )

    def embed_text(self, text):
        """
        Convert a single text string to a vector using Ollama.
        
        Args:
            text: Any string
        
        Returns:
            numpy array of 768 floats
        
        Example:
            vector = model.embed_text("VPN not working")
            print(vector.shape)  # (768,)
        """
        response = requests.post(
            f"{self.ollama_url}/api/embeddings",
            json={
                "model" : self.model_name,
                "prompt": text
            },
            timeout=30
        )
        response.raise_for_status()

        vector = np.array(
            response.json()["embedding"],
            dtype=np.float32
        )

        # Normalize vector (important for similarity search)
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm

        return vector

    def embed_texts(self, texts):
        """
        Convert multiple texts to vectors.
        Calls embed_text() for each (Ollama doesn't batch natively).
        
        Args:
            texts: List of strings
        
        Returns:
            numpy array of shape (len(texts), 768)
        """
        print(f"   Embedding {len(texts)} documents...")
        vectors = []

        for i, text in enumerate(texts):
            vector = self.embed_text(text)
            vectors.append(vector)
            if (i + 1) % 5 == 0:
                print(f"   Progress: {i+1}/{len(texts)}")

        return np.array(vectors, dtype=np.float32)

    def similarity(self, text1, text2):
        """
        Calculate how similar two texts are.
        Returns score between 0.0 (different) and 1.0 (identical)
        
        Example:
            score = model.similarity(
                "VPN broken", 
                "VPN not working"
            )
            print(score)  # 0.89 → very similar! ✅
        """
        vec1  = self.embed_text(text1)
        vec2  = self.embed_text(text2)
        score = float(np.dot(vec1, vec2))
        return round(score, 4)