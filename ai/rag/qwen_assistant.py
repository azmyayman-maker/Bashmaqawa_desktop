"""
Smart Assistant - Powered by local Qwen 3 via Ollama.
Provides intelligent database querying, document Q&A, and natural language understanding.
"""
from typing import Optional, Dict, Any, List
from PySide6.QtCore import QThread, Signal

from .vector_store import VectorStore
from .document_loader import DocumentLoader
from .local_query_engine import LocalQueryEngine
from ai.smart_ai_engine import get_smart_ai_engine


class QwenSmartAssistant:
    """
    Smart Assistant powered by local Qwen 3 via Ollama.
    
    Capabilities:
    - Document Q&A using RAG (Retrieval-Augmented Generation)
    - Database querying via Text-to-SQL (using local Qwen 3)
    - Natural language understanding for Arabic and English
    """
    
    def __init__(
        self,
        vector_store: Optional[VectorStore] = None,
        db_path: str = "bashmaqawal.db",
        config_path: str = "config.json"
    ):
        """
        Initialize Smart Assistant.
        
        Args:
            vector_store: VectorStore instance for document RAG
            db_path: Path to SQLite database
            config_path: Path to config.json
        """
        # Initialize components
        self.vector_store = vector_store or VectorStore()
        self.db_path = db_path
        
        # Initialize Smart AI Engine (uses local Ollama/Qwen 3)
        self.ai_engine = get_smart_ai_engine()
        
        # Initialize local query engine (keyword-based fallback)
        self.local_engine = LocalQueryEngine(db_path)
        
        # State
        self._available = None
        self._last_classification = None
    
    def is_available(self) -> bool:
        """
        Check if AI (Ollama/Qwen 3) is available.
        
        Returns:
            True if AI can be used, False otherwise
        """
        if self._available is None:
            self._available = self.ai_engine.is_available()
        
        return self._available
    
    def reset_availability(self):
        """Reset availability cache to recheck."""
        self._available = None
    
    def ask(self, question: str) -> Dict[str, Any]:
        """
        Ask a question - uses local Qwen 3 via Ollama.
        
        Args:
            question: User's question in Arabic or English
            
        Returns:
            Dict with 'success', 'answer', 'sources', and optionally 'sql'
        """
        # Check if AI is available
        if not self.is_available():
            # AI not available - use local keyword-based engine
            if self.local_engine.can_handle(question):
                return self.local_engine.query(question)
            else:
                return {
                    'success': False,
                    'answer': "عذراً، خدمة الذكاء الاصطناعي (Ollama) غير متاحة.\n\n"
                             "تأكد من تشغيل Ollama ثم أعد المحاولة.\n"
                             "للتشغيل: افتح terminal واكتب: ollama serve",
                    'sources': [],
                    'type': 'ai_unavailable'
                }
        
        # AI is available - use SmartAIEngine
        try:
            result = self.ai_engine.ask(question)
            
            # If AI failed, try local fallback
            if not result.get('success') and self.local_engine.can_handle(question):
                return self.local_engine.query(question)
            
            return result
        
        except Exception as e:
            # On error, try local fallback
            if self.local_engine.can_handle(question):
                return self.local_engine.query(question)
            
            return {
                'success': False,
                'answer': f"حدث خطأ: {str(e)}",
                'sources': [],
                'error': str(e)
            }
    
    def _handle_document_query(self, question: str) -> Dict[str, Any]:
        """
        Handle document-based queries using RAG.
        
        Args:
            question: User's question
            
        Returns:
            Response dict with answer and sources
        """
        # Search vector store
        results = self.vector_store.search(question, k=5)
        
        if not results:
            return {
                'success': False,
                'answer': "لم أجد معلومات متعلقة بسؤالك في المستندات المحملة. يرجى تحميل المستندات ذات الصلة أولاً.",
                'sources': []
            }
        
        # Build context from top results
        context_parts = []
        sources = []
        
        for content, score, metadata in results:
            if score > 0.3:  # Relevance threshold
                context_parts.append(content)
                sources.append({
                    'content': content[:200] + "...",
                    'source': metadata.get('source', 'unknown'),
                    'relevance': round(score, 2)
                })
        
        context = "\n\n".join(context_parts[:3])  # Top 3 results
        
        # Generate answer using Qwen
        prompt = f"""بناءً على المعلومات التالية من المستندات، أجب على السؤال بدقة ووضوح.

**المعلومات المتاحة:**
{context}

**السؤال:**
{question}

**الإجابة:**"""
        
        try:
            response = self.qwen.generate(
                prompt=prompt,
                system="أنت مساعد ذكي متخصص في مشاريع البناء والتشييد. أجب بناءً على المعلومات المتاحة فقط. إذا لم تجد الإجابة، قل ذلك بوضوح.",
                temperature=0.5
            )
            
            answer = self.qwen.extract_response_text(response)
            
            return {
                'success': True,
                'answer': answer,
                'sources': sources,
                'type': 'document_rag'
            }
        
        except Exception as e:
            # Fallback: return context directly
            return {
                'success': True,
                'answer': f"بناءً على المستندات المتاحة:\n\n{context[:500]}...",
                'sources': sources,
                'type': 'document_rag',
                'fallback': True
            }
    
    def _handle_database_query(self, question: str, agent: str) -> Dict[str, Any]:
        """
        Handle database queries using Text-to-SQL and specialized agents.
        
        Args:
            question: User's question
            agent: Agent type (hr_agent, financial_agent, project_manager_agent)
            
        Returns:
            Response dict with answer, SQL, and results
        """
        # Get agent-specific system prompt
        system_prompt = get_agent_prompt(agent.replace('_agent', ''))
        
        # Generate and execute SQL
        sql_result = self.text_to_sql.query_and_explain(question)
        
        if not sql_result['success']:
            return {
                'success': False,
                'answer': f"عذراً، لم أتمكن من الإجابة على سؤالك: {sql_result.get('error', 'خطأ غير معروف')}",
                'sources': [],
                'error': sql_result.get('error')
            }
        
        # Enhance explanation using agent-specific prompt
        if sql_result.get('results'):
            enhanced_prompt = f"""كوكيل متخصص، قدم إجابة محسّنة بناءً على نتائج قاعدة البيانات.

**السؤال الأصلي:** {question}

**البيانات من قاعدة البيانات:**
{sql_result['results']}

**التعليمات:**
- قدم إجابة طبيعية ومنظمة
- أضف تحليلات أو رؤى حسب اختصاصك
- استخدم اللغة المناسبة (عربي أو إنجليزي حسب السؤال)

**الإجابة المحسّنة:**"""
            
            try:
                enhanced_response = self.qwen.generate(
                    prompt=enhanced_prompt,
                    system=system_prompt,
                    temperature=0.5,
                    max_tokens=500
                )
                
                answer = self.qwen.extract_response_text(enhanced_response)
            
            except:
                # Fallback to original explanation
                answer = sql_result.get('explanation', 'تم تنفيذ الاستعلام بنجاح.')
        else:
            answer = "لم يتم العثور على نتائج في قاعدة البيانات."
        
        return {
            'success': True,
            'answer': answer,
            'sources': [{'type': 'database', 'sql': sql_result.get('sql')}],
            'sql': sql_result.get('sql'),
            'results': sql_result.get('results', []),
            'row_count': sql_result.get('row_count', 0),
            'type': 'database',
            'agent': agent
        }
    
    def _handle_hybrid_query(self, question: str) -> Dict[str, Any]:
        """
        Handle queries that might need both documents and database.
        
        Args:
            question: User's question
            
        Returns:
            Combined response from documents and database
        """
        # Try database first for general queries
        db_result = self.text_to_sql.query_and_explain(question)
        
        if db_result['success'] and db_result.get('results'):
            # Database has relevant data
            return {
                'success': True,
                'answer': db_result['explanation'],
                'sources': [{'type': 'database', 'sql': db_result['sql']}],
                'sql': db_result['sql'],
                'results': db_result['results'],
                'type': 'hybrid_database'
            }
        
        # Fallback to documents
        return self._handle_document_query(question)
    
    def index_document(self, file_path: str) -> bool:
        """
        Index a document for future queries.
        
        Args:
            file_path: Path to PDF, TXT, or DOCX file
            
        Returns:
            True if successful
        """
        loader = DocumentLoader()
        
        try:
            if file_path.lower().endswith('.pdf'):
                chunks = loader.load_pdf(file_path)
            elif file_path.lower().endswith('.txt'):
                chunks = loader.load_text(file_path)
            else:
                print(f"[QwenSmartAssistant] Unsupported file type: {file_path}")
                return False
            
            count = self.vector_store.add_documents(chunks)
            print(f"[QwenSmartAssistant] Indexed {count} chunks from {file_path}")
            return True
        
        except Exception as e:
            print(f"[QwenSmartAssistant] Failed to index {file_path}: {e}")
            return False
    
    def get_document_count(self) -> int:
        """Get number of indexed document chunks."""
        return self.vector_store.count
    
    def get_last_classification(self) -> Optional[Dict[str, Any]]:
        """Get the classification result from the last query."""
        return self._last_classification


class AssistantWorker(QThread):
    """
    QThread worker for running assistant queries asynchronously.
    Keeps UI responsive during AI inference.
    """
    
    response_ready = Signal(dict)
    error_occurred = Signal(str)
    indexing_complete = Signal(bool, str)
    
    def __init__(self, assistant: QwenSmartAssistant, parent=None):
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
