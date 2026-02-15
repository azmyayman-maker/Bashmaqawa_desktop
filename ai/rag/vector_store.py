"""
Vector Store for RAG System.
Uses FAISS for efficient similarity search of document embeddings.
"""
import os
import json
from typing import List, Optional, Tuple
from dataclasses import asdict


class VectorStore:
    """
    FAISS-based vector store for document embeddings.
    Supports multilingual embeddings (Arabic + English).
    """
    
    def __init__(self, persist_dir: str = "./vector_db"):
        """
        Initialize the vector store.
        
        Args:
            persist_dir: Directory to persist the vector index
        """
        self.persist_dir = persist_dir
        self.store = None
        self.embeddings = None
        self._faiss_available = False
        self._langchain_available = False
        self._chunks_metadata = []  # Store metadata alongside vectors
        
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check available dependencies."""
        try:
            import faiss
            self._faiss_available = True
        except ImportError:
            print("[VectorStore] FAISS not installed. Run: pip install faiss-cpu")
        
        try:
            from langchain_community.vectorstores import FAISS as LangchainFAISS
            from langchain_community.embeddings import HuggingFaceEmbeddings
            self._langchain_available = True
        except ImportError:
            print("[VectorStore] LangChain not available for vector store.")
    
    def _get_embeddings(self):
        """Get or create the embedding model."""
        if self.embeddings is None:
            if self._langchain_available:
                from langchain_community.embeddings import HuggingFaceEmbeddings
                # Multilingual model that works well with Arabic
                self.embeddings = HuggingFaceEmbeddings(
                    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
                    model_kwargs={'device': 'cpu'},
                    encode_kwargs={'normalize_embeddings': True}
                )
            else:
                # Fallback to simple embeddings
                self.embeddings = SimpleEmbeddings()
        return self.embeddings
    
    def add_documents(self, chunks: List) -> int:
        """
        Add document chunks to the vector store.
        
        Args:
            chunks: List of DocumentChunk objects
            
        Returns:
            Number of chunks added
        """
        if not chunks:
            return 0
        
        embeddings = self._get_embeddings()
        
        if self._langchain_available:
            return self._add_documents_langchain(chunks)
        else:
            return self._add_documents_fallback(chunks)
    
    def _add_documents_langchain(self, chunks: List) -> int:
        """Add documents using LangChain FAISS."""
        from langchain_community.vectorstores import FAISS as LangchainFAISS
        from langchain.schema import Document
        
        # Convert chunks to LangChain documents
        documents = [
            Document(
                page_content=chunk.content,
                metadata={
                    "chunk_id": chunk.chunk_id,
                    "source": chunk.source,
                    **chunk.metadata
                }
            )
            for chunk in chunks
        ]
        
        embeddings = self._get_embeddings()
        
        if self.store is None:
            self.store = LangchainFAISS.from_documents(documents, embeddings)
        else:
            self.store.add_documents(documents)
        
        self.save()
        return len(chunks)
    
    def _add_documents_fallback(self, chunks: List) -> int:
        """Fallback without LangChain - basic numpy/faiss."""
        if not self._faiss_available:
            print("[VectorStore] Cannot add documents - FAISS not available")
            return 0
        
        import faiss
        import numpy as np
        
        embeddings = self._get_embeddings()
        
        # Get embeddings for all chunks
        texts = [chunk.content for chunk in chunks]
        vectors = embeddings.embed_documents(texts)
        vectors = np.array(vectors).astype('float32')
        
        if self.store is None:
            # Create new index
            dim = vectors.shape[1]
            self.store = faiss.IndexFlatIP(dim)  # Inner Product for cosine similarity
        
        # Add vectors
        faiss.normalize_L2(vectors)
        self.store.add(vectors)
        
        # Store metadata
        for chunk in chunks:
            self._chunks_metadata.append({
                "content": chunk.content,
                "chunk_id": chunk.chunk_id,
                "source": chunk.source,
                **chunk.metadata
            })
        
        self.save()
        return len(chunks)
    
    def search(self, query: str, k: int = 5) -> List[Tuple[str, float, dict]]:
        """
        Search for similar documents.
        
        Args:
            query: Search query (Arabic or English)
            k: Number of results to return
            
        Returns:
            List of (content, score, metadata) tuples
        """
        if self.store is None:
            self.load()
            if self.store is None:
                return []
        
        if self._langchain_available and hasattr(self.store, 'similarity_search_with_score'):
            results = self.store.similarity_search_with_score(query, k=k)
            return [
                (doc.page_content, score, doc.metadata)
                for doc, score in results
            ]
        else:
            return self._search_fallback(query, k)
    
    def _search_fallback(self, query: str, k: int) -> List[Tuple[str, float, dict]]:
        """Fallback search implementation."""
        if not self._faiss_available or self.store is None:
            return []
        
        import faiss
        import numpy as np
        
        embeddings = self._get_embeddings()
        query_vec = np.array([embeddings.embed_query(query)]).astype('float32')
        faiss.normalize_L2(query_vec)
        
        scores, indices = self.store.search(query_vec, k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self._chunks_metadata):
                meta = self._chunks_metadata[idx]
                results.append((meta["content"], float(score), meta))
        
        return results
    
    def save(self):
        """Persist the vector store to disk."""
        os.makedirs(self.persist_dir, exist_ok=True)
        
        if self._langchain_available and hasattr(self.store, 'save_local'):
            self.store.save_local(self.persist_dir)
        elif self._faiss_available and self.store is not None:
            import faiss
            faiss.write_index(self.store, os.path.join(self.persist_dir, "index.faiss"))
            with open(os.path.join(self.persist_dir, "metadata.json"), 'w', encoding='utf-8') as f:
                json.dump(self._chunks_metadata, f, ensure_ascii=False)
    
    def load(self) -> bool:
        """Load vector store from disk."""
        if not os.path.exists(self.persist_dir):
            return False
        
        if self._langchain_available:
            try:
                from langchain_community.vectorstores import FAISS as LangchainFAISS
                embeddings = self._get_embeddings()
                self.store = LangchainFAISS.load_local(
                    self.persist_dir, 
                    embeddings,
                    allow_dangerous_deserialization=True
                )
                return True
            except Exception as e:
                print(f"[VectorStore] Failed to load LangChain store: {e}")
        
        if self._faiss_available:
            try:
                import faiss
                index_path = os.path.join(self.persist_dir, "index.faiss")
                meta_path = os.path.join(self.persist_dir, "metadata.json")
                
                if os.path.exists(index_path):
                    self.store = faiss.read_index(index_path)
                    if os.path.exists(meta_path):
                        with open(meta_path, 'r', encoding='utf-8') as f:
                            self._chunks_metadata = json.load(f)
                    return True
            except Exception as e:
                print(f"[VectorStore] Failed to load FAISS index: {e}")
        
        return False
    
    def clear(self):
        """Clear the vector store."""
        self.store = None
        self._chunks_metadata = []
        if os.path.exists(self.persist_dir):
            import shutil
            shutil.rmtree(self.persist_dir)
    
    @property
    def count(self) -> int:
        """Get number of documents in store."""
        if self.store is None:
            return 0
        if hasattr(self.store, 'index'):
            return self.store.index.ntotal
        elif hasattr(self.store, 'ntotal'):
            return self.store.ntotal
        return len(self._chunks_metadata)


class SimpleEmbeddings:
    """
    Simple TF-IDF based embeddings as fallback.
    Not as good as transformer embeddings but works without heavy dependencies.
    """
    
    def __init__(self):
        self.vectorizer = None
        self._fitted = False
    
    def _ensure_vectorizer(self):
        if self.vectorizer is None:
            from sklearn.feature_extraction.text import TfidfVectorizer
            self.vectorizer = TfidfVectorizer(
                max_features=384,  # Match transformer dimension
                ngram_range=(1, 2)
            )
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple documents."""
        self._ensure_vectorizer()
        
        if not self._fitted:
            vectors = self.vectorizer.fit_transform(texts)
            self._fitted = True
        else:
            vectors = self.vectorizer.transform(texts)
        
        return vectors.toarray().tolist()
    
    def embed_query(self, text: str) -> List[float]:
        """Embed a single query."""
        self._ensure_vectorizer()
        
        if not self._fitted:
            # Fit on the query itself (not ideal but works for testing)
            vectors = self.vectorizer.fit_transform([text])
            self._fitted = True
        else:
            vectors = self.vectorizer.transform([text])
        
        return vectors.toarray()[0].tolist()
