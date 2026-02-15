"""
OllamaWorker - QThread-based async wrapper for Ollama operations.
Keeps UI responsive during LLM inference.
"""
from typing import Optional, List, Dict
from PySide6.QtCore import QThread, Signal

from .service import OllamaService, get_ollama_service


class OllamaWorker(QThread):
    """
    QThread worker for running Ollama requests asynchronously.
    Emits signals for response handling in the main UI thread.
    
    Signals:
        response_ready(str): Complete response text
        streaming_chunk(str): Individual chunk during streaming
        chat_response_ready(dict): Complete chat response with message
        error_occurred(str): Error message on failure
        generation_started(): Emitted when generation begins
        generation_finished(): Emitted when generation completes
    """
    
    # Signals for communication with UI
    response_ready = Signal(str)
    streaming_chunk = Signal(str)
    chat_response_ready = Signal(dict)
    error_occurred = Signal(str)
    generation_started = Signal()
    generation_finished = Signal()
    
    def __init__(self, service: Optional[OllamaService] = None, parent=None):
        """
        Initialize OllamaWorker.
        
        Args:
            service: OllamaService instance (uses singleton if None)
            parent: Parent QObject
        """
        super().__init__(parent)
        self.service = service or get_ollama_service()
        
        # Task configuration
        self._task_type: Optional[str] = None
        self._prompt: str = ""
        self._messages: List[Dict[str, str]] = []
        self._system: Optional[str] = None
        self._model: Optional[str] = None
        self._streaming: bool = False
        self._temperature: float = 0.7
        
    def generate_async(self, prompt: str, 
                       system: Optional[str] = None,
                       model: Optional[str] = None,
                       streaming: bool = False,
                       temperature: float = 0.7):
        """
        Queue a text generation request.
        
        Args:
            prompt: User prompt
            system: System prompt for model behavior
            model: Model name (uses config default if None)
            streaming: Enable streaming response
            temperature: Creativity (0.0-1.0)
        """
        self._task_type = "generate"
        self._prompt = prompt
        self._system = system
        self._model = model
        self._streaming = streaming
        self._temperature = temperature
        self.start()
    
    def chat_async(self, messages: List[Dict[str, str]],
                   system: Optional[str] = None,
                   model: Optional[str] = None,
                   temperature: float = 0.7):
        """
        Queue a chat conversation request.
        
        Args:
            messages: List of {'role': 'user'|'assistant', 'content': '...'}
            system: System prompt
            model: Model name (uses config default if None)
            temperature: Creativity (0.0-1.0)
        """
        self._task_type = "chat"
        self._messages = messages
        self._system = system
        self._model = model
        self._temperature = temperature
        self.start()
    
    def check_available_async(self):
        """Queue a health check operation."""
        self._task_type = "health_check"
        self.start()
    
    def run(self):
        """Execute the queued task in background thread."""
        self.generation_started.emit()
        
        try:
            if self._task_type == "generate":
                self._run_generate()
            elif self._task_type == "chat":
                self._run_chat()
            elif self._task_type == "health_check":
                self._run_health_check()
            else:
                self.error_occurred.emit(f"Unknown task type: {self._task_type}")
                
        except ConnectionError as e:
            self.error_occurred.emit(f"خطأ في الاتصال: {e}")
        except RuntimeError as e:
            self.error_occurred.emit(f"خطأ في التنفيذ: {e}")
        except Exception as e:
            self.error_occurred.emit(f"خطأ غير متوقع: {e}")
        finally:
            self.generation_finished.emit()
    
    def _run_generate(self):
        """Execute text generation."""
        if self._streaming:
            # Streaming mode - emit chunks as they arrive
            def on_chunk(chunk: str):
                self.streaming_chunk.emit(chunk)
            
            full_response = self.service.generate_streaming(
                prompt=self._prompt,
                callback=on_chunk,
                model=self._model,
                system=self._system,
                temperature=self._temperature
            )
            self.response_ready.emit(full_response)
        else:
            # Non-streaming mode
            result = self.service.generate(
                prompt=self._prompt,
                model=self._model,
                system=self._system,
                temperature=self._temperature
            )
            self.response_ready.emit(result.get('response', ''))
    
    def _run_chat(self):
        """Execute chat conversation."""
        result = self.service.chat(
            messages=self._messages,
            model=self._model,
            system=self._system,
            temperature=self._temperature
        )
        self.chat_response_ready.emit(result)
        
        # Also emit as text response for simple handlers
        message = result.get('message', {})
        content = message.get('content', '')
        self.response_ready.emit(content)
    
    def _run_health_check(self):
        """Check Ollama availability."""
        available = self.service.is_available()
        model_ready = self.service.is_model_loaded() if available else False
        
        if available and model_ready:
            self.response_ready.emit("ready")
        elif available:
            self.response_ready.emit("model_not_loaded")
        else:
            self.error_occurred.emit("server_unavailable")


class OllamaWorkerPool:
    """
    Pool of OllamaWorkers for managing multiple concurrent requests.
    Useful when you need to track multiple independent operations.
    """
    
    def __init__(self, service: Optional[OllamaService] = None, max_workers: int = 3):
        """
        Initialize worker pool.
        
        Args:
            service: Shared OllamaService instance
            max_workers: Maximum number of concurrent workers
        """
        self.service = service or get_ollama_service()
        self.max_workers = max_workers
        self._active_workers: List[OllamaWorker] = []
    
    def get_worker(self) -> Optional[OllamaWorker]:
        """
        Get an available worker from the pool.
        
        Returns:
            New OllamaWorker if under limit, None if pool exhausted
        """
        # Clean up finished workers
        self._active_workers = [w for w in self._active_workers if w.isRunning()]
        
        if len(self._active_workers) >= self.max_workers:
            return None
        
        worker = OllamaWorker(self.service)
        self._active_workers.append(worker)
        
        # Auto-cleanup when finished
        worker.finished.connect(lambda: self._cleanup_worker(worker))
        
        return worker
    
    def _cleanup_worker(self, worker: OllamaWorker):
        """Remove finished worker from active list."""
        if worker in self._active_workers:
            self._active_workers.remove(worker)
    
    def active_count(self) -> int:
        """Get number of currently running workers."""
        self._active_workers = [w for w in self._active_workers if w.isRunning()]
        return len(self._active_workers)
    
    def cancel_all(self):
        """Request cancellation of all active workers."""
        for worker in self._active_workers:
            if worker.isRunning():
                worker.requestInterruption()
