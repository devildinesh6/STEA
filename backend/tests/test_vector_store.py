# backend/tests/test_vector_store.py
# ============================================================
# Unit Tests — Vector Store (FAISS)
#
# Tests:
#   → Add documents
#   → Search returns results
#   → Clear works correctly
#   → Empty store handled gracefully
#   → Size property works
# ============================================================

import pytest
import numpy as np
from unittest.mock import MagicMock, patch


class TestVectorStore:
    """Tests for VectorStore class"""

    def setup_method(self):
        """
        Setup before each test.
        Mock the EmbeddingsModel so we don't
        need Ollama running during tests.
        """
        with patch('rag.vector_store.EmbeddingsModel') as mock_emb:
            # Create fake embedding model
            mock_instance = MagicMock()
            mock_instance.dimensions = 384

            # Fake embed_text — returns random 384-dim vector
            mock_instance.embed_text.side_effect = (
                lambda text: np.random.rand(384).astype(np.float32)
            )

            # Fake embed_texts — returns random vectors for each text
            mock_instance.embed_texts.side_effect = (
                lambda texts: np.random.rand(
                    len(texts), 384
                ).astype(np.float32)
            )

            mock_emb.return_value = mock_instance
            from rag.vector_store import VectorStore
            self.store = VectorStore()

    def test_initial_size_is_zero(self):
        """New store should be empty"""
        assert self.store.size == 0

    def test_add_single_document(self):
        """Adding one document should increase size to 1"""
        self.store.add_document(
            text     = "VPN troubleshooting guide",
            metadata = {"type": "kb_article", "id": "KB001"}
        )
        assert self.store.size == 1

    def test_add_multiple_documents(self):
        """Adding multiple documents should increase size correctly"""
        texts = [
            "VPN not connecting",
            "Printer not working",
            "Email server down"
        ]
        self.store.add_documents(texts)
        assert self.store.size == 3

    def test_add_document_with_metadata(self):
        """Document metadata should be stored correctly"""
        metadata = {
            "type"  : "kb_article",
            "id"    : "KB001",
            "title" : "VPN Guide"
        }
        self.store.add_document(
            text     = "VPN troubleshooting guide",
            metadata = metadata
        )
        assert self.store.metadata[0]["type"]  == "kb_article"
        assert self.store.metadata[0]["id"]    == "KB001"
        assert self.store.metadata[0]["title"] == "VPN Guide"

    def test_add_document_without_metadata(self):
        """Document without metadata should use empty dict"""
        self.store.add_document(text="Some document")
        assert self.store.metadata[0] == {}

    def test_search_returns_results(self):
        """Search should return results after documents added"""
        self.store.add_documents([
            "VPN not connecting",
            "Printer offline",
            "Email issue"
        ])
        results = self.store.search("VPN problem", top_k=2)
        assert len(results) > 0
        assert len(results) <= 2

    def test_search_result_has_required_keys(self):
        """Each search result must have text, metadata, score"""
        self.store.add_document(
            text     = "VPN guide",
            metadata = {"type": "kb_article"}
        )
        results = self.store.search("VPN", top_k=1)
        assert len(results) > 0
        assert "text"     in results[0]
        assert "metadata" in results[0]
        assert "score"    in results[0]

    def test_search_empty_store_returns_empty(self):
        """Searching empty store should return empty list"""
        results = self.store.search("VPN problem", top_k=3)
        assert results == []

    def test_search_text_returns_strings(self):
        """search_text() should return list of strings"""
        self.store.add_document(text="VPN guide")
        results = self.store.search_text("VPN", top_k=1)
        assert isinstance(results, list)
        assert all(isinstance(r, str) for r in results)

    def test_search_respects_top_k(self):
        """Search should not return more than top_k results"""
        texts = [f"Document {i}" for i in range(10)]
        self.store.add_documents(texts)
        results = self.store.search("Document", top_k=3)
        assert len(results) <= 3

    def test_clear_empties_store(self):
        """Clear should remove all documents"""
        self.store.add_documents(["Doc 1", "Doc 2", "Doc 3"])
        assert self.store.size == 3
        self.store.clear()
        assert self.store.size == 0

    def test_clear_empties_documents_list(self):
        """Clear should empty the documents list"""
        self.store.add_document(text="Test doc")
        self.store.clear()
        assert len(self.store.documents) == 0

    def test_clear_empties_metadata_list(self):
        """Clear should empty the metadata list"""
        self.store.add_document(
            text     = "Test doc",
            metadata = {"type": "kb_article"}
        )
        self.store.clear()
        assert len(self.store.metadata) == 0

    def test_add_documents_with_empty_list(self):
        """Adding empty list should not change store size"""
        self.store.add_documents([])
        assert self.store.size == 0

    def test_documents_stored_correctly(self):
        """Original text should be stored and retrievable"""
        text = "This is a test KB article about VPN"
        self.store.add_document(text=text)
        assert self.store.documents[0] == text

    def test_search_after_clear_returns_empty(self):
        """Search after clear should return empty"""
        self.store.add_documents(["Doc 1", "Doc 2"])
        self.store.clear()
        results = self.store.search("Doc", top_k=3)
        assert results == []
