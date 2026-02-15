"""
Document Loader for RAG System.
Handles PDF parsing, text extraction, and chunking for vector embedding.
"""
import os
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class DocumentChunk:
    """A chunk of document text with metadata."""
    content: str
    metadata: Dict
    chunk_id: int
    source: str


class DocumentLoader:
    """
    Loads and processes documents for the RAG system.
    Supports PDF, TXT, and DOCX files.
    """
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize the document loader.
        
        Args:
            chunk_size: Maximum characters per chunk
            chunk_overlap: Overlap between consecutive chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self._langchain_available = False
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check if LangChain dependencies are available."""
        try:
            from langchain.text_splitter import RecursiveCharacterTextSplitter
            from langchain_community.document_loaders import PyPDFLoader
            self._langchain_available = True
        except ImportError:
            print("[RAG] LangChain not installed. Using fallback PDF parser.")
            self._langchain_available = False
    
    def load_pdf(self, pdf_path: str) -> List[DocumentChunk]:
        """
        Load and chunk a PDF document.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            List of DocumentChunk objects
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        if self._langchain_available:
            return self._load_pdf_langchain(pdf_path)
        else:
            return self._load_pdf_fallback(pdf_path)
    
    def _load_pdf_langchain(self, pdf_path: str) -> List[DocumentChunk]:
        """Load PDF using LangChain."""
        from langchain_community.document_loaders import PyPDFLoader
        from langchain.text_splitter import RecursiveCharacterTextSplitter
        
        loader = PyPDFLoader(pdf_path)
        pages = loader.load()
        
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=["\n\n", "\n", ".", "!", "?", "،", "。", " ", ""]
        )
        
        chunks = splitter.split_documents(pages)
        
        return [
            DocumentChunk(
                content=chunk.page_content,
                metadata={
                    "page": chunk.metadata.get("page", 0),
                    **chunk.metadata
                },
                chunk_id=i,
                source=pdf_path
            )
            for i, chunk in enumerate(chunks)
        ]
    
    def _load_pdf_fallback(self, pdf_path: str) -> List[DocumentChunk]:
        """Fallback PDF loading without LangChain."""
        try:
            import pypdf
        except ImportError:
            # Try PyPDF2 as alternative
            try:
                import PyPDF2 as pypdf
            except ImportError:
                raise ImportError("Neither pypdf nor PyPDF2 installed. Run: pip install pypdf")
        
        chunks = []
        
        with open(pdf_path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            full_text = ""
            
            for page_num, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                full_text += f"\n[Page {page_num + 1}]\n{text}"
        
        # Simple chunking
        words = full_text.split()
        current_chunk = []
        current_length = 0
        chunk_id = 0
        
        for word in words:
            current_chunk.append(word)
            current_length += len(word) + 1
            
            if current_length >= self.chunk_size:
                chunk_text = " ".join(current_chunk)
                chunks.append(DocumentChunk(
                    content=chunk_text,
                    metadata={"source_type": "pdf"},
                    chunk_id=chunk_id,
                    source=pdf_path
                ))
                chunk_id += 1
                # Keep overlap
                overlap_words = current_length // 5  # ~20% overlap
                current_chunk = current_chunk[-overlap_words:]
                current_length = sum(len(w) + 1 for w in current_chunk)
        
        # Don't forget the last chunk
        if current_chunk:
            chunks.append(DocumentChunk(
                content=" ".join(current_chunk),
                metadata={"source_type": "pdf"},
                chunk_id=chunk_id,
                source=pdf_path
            ))
        
        return chunks
    
    def load_text(self, text_path: str) -> List[DocumentChunk]:
        """Load and chunk a plain text file."""
        with open(text_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return self._chunk_text(content, text_path)
    
    def load_from_string(self, text: str, source: str = "string") -> List[DocumentChunk]:
        """Create chunks from a raw string."""
        return self._chunk_text(text, source)
    
    def _chunk_text(self, text: str, source: str) -> List[DocumentChunk]:
        """Split text into chunks."""
        chunks = []
        words = text.split()
        current_chunk = []
        current_length = 0
        chunk_id = 0
        
        for word in words:
            current_chunk.append(word)
            current_length += len(word) + 1
            
            if current_length >= self.chunk_size:
                chunk_text = " ".join(current_chunk)
                chunks.append(DocumentChunk(
                    content=chunk_text,
                    metadata={},
                    chunk_id=chunk_id,
                    source=source
                ))
                chunk_id += 1
                overlap_words = max(1, len(current_chunk) // 5)
                current_chunk = current_chunk[-overlap_words:]
                current_length = sum(len(w) + 1 for w in current_chunk)
        
        if current_chunk:
            chunks.append(DocumentChunk(
                content=" ".join(current_chunk),
                metadata={},
                chunk_id=chunk_id,
                source=source
            ))
        
        return chunks
    
    def extract_contract_sections(self, chunks: List[DocumentChunk]) -> Dict[str, List[DocumentChunk]]:
        """
        Extract key sections from contract documents.
        Identifies: penalty clauses, payment terms, scope of work, etc.
        
        Args:
            chunks: List of document chunks
            
        Returns:
            Dictionary mapping section names to their chunks
        """
        sections = {
            "penalty": [],      # بند الجزاءات
            "payment": [],      # شروط الدفع
            "scope": [],        # نطاق العمل
            "timeline": [],     # الجدول الزمني
            "materials": [],    # المواد
            "warranty": [],     # الضمان
            "general": []       # عام
        }
        
        # Arabic and English keywords for each section
        keywords = {
            "penalty": ["جزاء", "غرامة", "تأخير", "penalty", "fine", "delay"],
            "payment": ["دفع", "سداد", "قسط", "payment", "installment", "invoice"],
            "scope": ["نطاق", "أعمال", "بنود", "scope", "work", "tasks"],
            "timeline": ["مدة", "جدول", "تاريخ", "timeline", "schedule", "deadline"],
            "materials": ["مواد", "خامات", "توريد", "materials", "supply", "quantity"],
            "warranty": ["ضمان", "صيانة", "warranty", "maintenance", "guarantee"]
        }
        
        for chunk in chunks:
            content_lower = chunk.content.lower()
            categorized = False
            
            for section, kw_list in keywords.items():
                for kw in kw_list:
                    if kw in content_lower:
                        sections[section].append(chunk)
                        categorized = True
                        break
                if categorized:
                    break
            
            if not categorized:
                sections["general"].append(chunk)
        
        return sections
