# backend/rag/vector_store.py
# ============================================================
# Vector Store using FAISS
# Stores vectors and finds similar ones instantly
# ============================================================

import faiss
import numpy as np
import logging
from rag.embeddings import EmbeddingsModel

logger = logging.getLogger(__name__)


class VectorStore:
    """
    FAISS-based vector store for similarity search.
    
    Think of this as a special database where:
      → You store documents as vectors
      → You search by meaning, not keywords
      → Returns most similar documents instantly
    
    Two types of documents we store:
      1. Knowledge Base articles
      2. Historical resolved tickets
    """

    def __init__(self):
        self.embeddings     = EmbeddingsModel()
        self.dimensions     = self.embeddings.dimensions  # 384

        # FAISS index - the core search engine
        # IndexFlatIP = Inner Product search (best for normalized vectors)
        self.index          = faiss.IndexFlatIP(self.dimensions)

        # Metadata storage
        # FAISS only stores vectors, not text
        # We store the original text separately
        self.documents      = []   # List of original text
        self.metadata       = []   # List of metadata dicts

    @property
    def size(self):
        """How many documents are in the store."""
        return self.index.ntotal

    def add_document(self, text, metadata=None):
        """
        Add a single document to the vector store.
        
        Args:
            text     : Document text (KB article, ticket description)
            metadata : Extra info about the document
                       e.g. {"type": "kb_article", "id": "KB001", 
                              "title": "VPN Troubleshooting"}
        
        Example:
            store.add_document(
                text="VPN not connecting. Required info: OS version, 
                      VPN client version, error message",
                metadata={"type": "kb_article", "id": "KB001"}
            )
        """
        # Convert text to vector
        vector = self.embeddings.embed_text(text)

        # FAISS needs 2D array: shape (1, 384)
        vector_2d = vector.reshape(1, -1)

        # Add to FAISS index
        self.index.add(vector_2d)

        # Store original text and metadata
        self.documents.append(text)
        self.metadata.append(metadata or {})

        logger.debug(f"Added document. Store size: {self.size}")

    def add_documents(self, texts, metadatas=None):
        """
        Add multiple documents at once (much faster than one by one!)
        
        Args:
            texts    : List of document texts
            metadatas: List of metadata dicts (optional)
        """
        if not texts:
            return

        # Convert all texts to vectors at once (batch = faster!)
        vectors = self.embeddings.embed_texts(texts)

        # Add all to FAISS at once
        self.index.add(vectors)

        # Store texts and metadata
        self.documents.extend(texts)
        if metadatas:
            self.metadata.extend(metadatas)
        else:
            self.metadata.extend([{} for _ in texts])

        logger.info(f"Added {len(texts)} documents. Store size: {self.size}")

    def search(self, query, top_k=3):
        """
        Find most similar documents to a query.
        
        Args:
            query : Search text (new ticket description)
            top_k : How many similar docs to return
        
        Returns:
            List of dicts with text, metadata, score
        
        Example:
            results = store.search(
                query="VPN not working after Windows update",
                top_k=3
            )
            for r in results:
                print(r['score'])     # 0.89
                print(r['text'])      # similar ticket text
                print(r['metadata'])  # {"type": "kb_article"...}
        """
        if self.size == 0:
            logger.warning("Vector store is empty!")
            return []

        # Convert query to vector
        query_vector = self.embeddings.embed_text(query)
        query_2d     = query_vector.reshape(1, -1)

        # Search FAISS - returns distances and indices
        # distances = similarity scores (higher = more similar)
        # indices   = position of matching documents
        distances, indices = self.index.search(
            query_2d,
            min(top_k, self.size)  # Can't return more than we have
        )

        # Build results list
        results = []
        for distance, idx in zip(distances[0], indices[0]):
            if idx == -1:  # FAISS returns -1 for empty slots
                continue

            results.append({
                "text"    : self.documents[idx],
                "metadata": self.metadata[idx],
                "score"   : round(float(distance), 4)
            })

        # Sort by score (highest first)
        results.sort(key=lambda x: x["score"], reverse=True)
        return results

    def search_text(self, query, top_k=3):
        """
        Same as search() but returns only the text content.
        Used when we just need text to pass to Claude.
        """
        results = self.search(query, top_k)
        return [r["text"] for r in results]
    

    def clear(self):
        """
        Wipe everything from memory completely.

        Why we need this:
          → Called at every startup
          → Ensures no stale data from previous run
          → Fresh data always loaded from ServiceNow
          → Core part of our security architecture

        Security benefit:
          → No old ticket data lingers in memory
          → Every startup = clean slate
          → ServiceNow always = single source of truth
        """
        self.index      = faiss.IndexFlatIP(self.dimensions)
        self.documents  = []
        self.metadata   = []
        logger.info("✅ Vector store cleared! Fresh start.")
