from PySide6.QtCore import QObject, Signal
from ai.rag.assistant import SmartAssistant, AssistantWorker
from src.app.container import container
import os

class RAGService(QObject):
    """
    Service for interacting with the RAG AI Agent.
    Wraps ai.rag.assistant.
    """
    response_ready = Signal(dict)
    error_occurred = Signal(str)
    
    def __init__(self):
        super().__init__()
        # We initialize SmartAssistant without DB manager for now 
        # (or passing a dummy if strictly required, but code says optional)
        try:
            self.assistant = SmartAssistant(use_openai=False) 
            self.worker = AssistantWorker(self.assistant)
            self.worker.response_ready.connect(self.response_ready)
            self.worker.error_occurred.connect(self.error_occurred)
        except Exception as e:
            print(f"RAG Service Init failed: {e}")
            self.assistant = None

    def ask(self, question: str):
        if not self.assistant:
            self.error_occurred.emit("AI Engine not initialized.")
            return
            
        self.worker.ask_async(question)
    
    def index_file(self, file_path: str):
        if not self.assistant:
            return
        self.worker.index_async(file_path)

container.register('RAGService', RAGService())
