"""
Smart Site Assistant - RAG-powered Q&A for construction documents.
Supports Arabic and English queries about contracts, blueprints, and project documents.
"""
from typing import Optional, List, Dict, Callable
from PySide6.QtCore import QThread, Signal


class SmartAssistant:
    """
    RAG-based assistant for answering questions about construction documents.
    Uses vector similarity search + LLM for accurate, context-aware answers.
    """
    
    def __init__(self, vector_store=None, use_openai: bool = True, api_key: str = None, db_manager=None):
        """
        Initialize the Smart Assistant.
        
        Args:
            vector_store: VectorStore instance (creates new if None)
            use_openai: Use OpenAI API (True) or local model (False)
            api_key: OpenAI API key (reads from env if None)
            db_manager: DatabaseManager instance for data queries
        """
        from .vector_store import VectorStore
        
        self.vector_store = vector_store or VectorStore()
        self.use_openai = use_openai
        self.api_key = api_key
        self.llm = None
        self.chain = None
        self._langchain_available = False
        
        # Initialize DataQueryAssistant if db_manager is provided
        self.data_assistant = None
        if db_manager and not use_openai: # Currently only supports Ollama for data intent
            from .data_assistant import DataQueryAssistant
            self.data_assistant = DataQueryAssistant(db_manager)
        
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check LangChain availability."""
        try:
            from langchain.chains import RetrievalQA
            self._langchain_available = True
        except ImportError:
            print("[SmartAssistant] LangChain not available. Using fallback mode.")
    
    def _get_llm(self):
        """Get or create the LLM instance."""
        if self.llm is not None:
            return self.llm
        
        if self.use_openai:
            try:
                from langchain_openai import ChatOpenAI
                import os
                
                api_key = self.api_key or os.getenv("OPENAI_API_KEY")
                if not api_key:
                    print("[SmartAssistant] OpenAI API key not found. Set OPENAI_API_KEY env var.")
                    return None
                
                self.llm = ChatOpenAI(
                    model="gpt-3.5-turbo",
                    temperature=0,
                    api_key=api_key
                )
            except ImportError:
                print("[SmartAssistant] langchain-openai not installed.")
                return None
        else:
            # Try Ollama for local LLM using our OllamaService
            try:
                from ai.ollama.service import get_ollama_service
                from config import load_config
                
                # Initialize service with app config
                cfg = load_config()
                service = get_ollama_service(cfg)
                
                # Check if Ollama server and model are available
                if not service.is_available():
                    print("[SmartAssistant] Ollama server not running. Start with: ollama serve")
                    return None
                    
                if not service.is_model_loaded():
                    print(f"[SmartAssistant] Model {service.config.model} not loaded. Run: ollama pull {service.config.model}")
                    return None
                
                # Create a LangChain-compatible wrapper if LangChain is available
                try:
                    from langchain_community.llms import Ollama as LangChainOllama
                    self.llm = LangChainOllama(
                        model=service.config.model,
                        base_url=service.config.base_url
                    )
                except ImportError:
                    # Fallback: use our native OllamaService directly
                    # This will work with our _fallback_answer method
                    print("[SmartAssistant] LangChain not available, using native Ollama service.")
                    self._ollama_service = service
                    return None
                    
            except Exception as e:
                print(f"[SmartAssistant] Ollama initialization error: {e}")
                return None
        
        return self.llm
    
    def _build_chain(self):
        """Build the RAG chain."""
        if self.chain is not None:
            return self.chain
        
        if not self._langchain_available:
            return None
        
        llm = self._get_llm()
        if llm is None:
            return None
        
        try:
            from langchain.chains import RetrievalQA
            from langchain.prompts import PromptTemplate
            
            # Custom prompt for construction domain
            prompt_template = """أنت مساعد ذكي متخصص في مشاريع البناء والتشييد.
استخدم المعلومات التالية للإجابة على السؤال. إذا لم تجد الإجابة في المعلومات المتاحة، قل ذلك بوضوح.

المعلومات المتاحة:
{context}

السؤال: {question}

الإجابة:"""
            
            prompt = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "question"]
            )
            
            self.chain = RetrievalQA.from_chain_type(
                llm=llm,
                chain_type="stuff",
                retriever=self.vector_store.store.as_retriever(
                    search_kwargs={"k": 5}
                ),
                chain_type_kwargs={"prompt": prompt},
                return_source_documents=True
            )
            
            return self.chain
            
        except Exception as e:
            print(f"[SmartAssistant] Failed to build chain: {e}")
            return None
    
    def ask(self, question: str) -> Dict:
        """
        Ask a question about the indexed documents or database data.
        
        Args:
            question: User's question (Arabic or English)
            
        Returns:
            Dict with 'answer', 'sources', and 'success' keys
        """
        # 1. Check if it's a data query (only if DataQueryAssistant is initialized)
        if self.data_assistant:
            classification = self.data_assistant.is_data_query(question)
            if classification.get("needs_db", False):
                return self.data_assistant.answer_data_query(question, classification)

        # 2. Try RAG chain for document queries
        chain = self._build_chain()
        if chain is not None:
            try:
                result = chain({"query": question})
                return {
                    "success": True,
                    "answer": result["result"],
                    "sources": [
                        {
                            "content": doc.page_content[:200] + "...",
                            "source": doc.metadata.get("source", "unknown")
                        }
                        for doc in result.get("source_documents", [])
                    ]
                }
            except Exception as e:
                print(f"[SmartAssistant] Chain error: {e}")
        
        # Fallback: simple retrieval without LLM
        return self._fallback_answer(question)
    
    def _fallback_answer(self, question: str) -> Dict:
        """
        Fallback answer using only vector search (no LLM).
        Returns relevant document excerpts.
        """
        results = self.vector_store.search(question, k=3)
        
        if not results:
            return {
                "success": False,
                "answer": "لم أجد معلومات متعلقة بسؤالك. يرجى تحميل المستندات أولاً.",
                "sources": []
            }
        
        # Combine top results
        answer_parts = ["بناءً على المستندات المتاحة، وجدت المعلومات التالية:\n"]
        sources = []
        
        for content, score, metadata in results:
            if score > 0.3:  # Relevance threshold
                answer_parts.append(f"• {content[:300]}...")
                sources.append({
                    "content": content[:200] + "...",
                    "source": metadata.get("source", "unknown"),
                    "relevance": round(score, 2)
                })
        
        return {
            "success": True,
            "answer": "\n\n".join(answer_parts),
            "sources": sources
        }
    
    def index_document(self, file_path: str) -> bool:
        """
        Index a document for future queries.
        
        Args:
            file_path: Path to PDF, TXT, or DOCX file
            
        Returns:
            True if successful
        """
        from .document_loader import DocumentLoader
        
        loader = DocumentLoader()
        
        try:
            if file_path.lower().endswith('.pdf'):
                chunks = loader.load_pdf(file_path)
            elif file_path.lower().endswith('.txt'):
                chunks = loader.load_text(file_path)
            else:
                print(f"[SmartAssistant] Unsupported file type: {file_path}")
                return False
            
            count = self.vector_store.add_documents(chunks)
            print(f"[SmartAssistant] Indexed {count} chunks from {file_path}")
            return True
            
        except Exception as e:
            print(f"[SmartAssistant] Failed to index {file_path}: {e}")
            return False
    
    def get_document_count(self) -> int:
        """Get number of indexed document chunks."""
        return self.vector_store.count


class AssistantWorker(QThread):
    """
    QThread worker for running assistant queries asynchronously.
    Keeps UI responsive during LLM inference.
    """
    
    response_ready = Signal(dict)
    error_occurred = Signal(str)
    indexing_complete = Signal(bool, str)
    
    def __init__(self, assistant: SmartAssistant, parent=None):
        super().__init__(parent)
        self.assistant = assistant
        self._task = None
        self._args = None
    
    def ask_async(self, question: str):
        """Queue an ask operation."""
        self._task = "ask"
        self._args = question
        self.start()
    
    def index_async(self, file_path: str):
        """Queue an indexing operation."""
        self._task = "index"
        self._args = file_path
        self.start()
    
    def run(self):
        """Execute the queued task."""
        try:
            if self._task == "ask":
                result = self.assistant.ask(self._args)
                self.response_ready.emit(result)
            elif self._task == "index":
                success = self.assistant.index_document(self._args)
                self.indexing_complete.emit(success, self._args)
        except Exception as e:
            self.error_occurred.emit(str(e))
