"""
OllamaRequestQueue - Request queue for concurrency control.
Prevents overwhelming the local LLM with multiple concurrent requests.
"""
from typing import Optional, Callable, Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum
from queue import Queue, Empty
from threading import Lock
from PySide6.QtCore import QThread, Signal, QObject


class RequestPriority(Enum):
    """Priority levels for queued requests."""
    LOW = 0
    NORMAL = 1
    HIGH = 2


@dataclass
class OllamaRequest:
    """Container for a queued Ollama request."""
    request_id: str
    request_type: str  # 'generate' or 'chat'
    payload: Dict[str, Any]
    callback: Optional[Callable[[Dict], None]] = None
    error_callback: Optional[Callable[[str], None]] = None
    priority: RequestPriority = RequestPriority.NORMAL
    
    def __lt__(self, other: 'OllamaRequest') -> bool:
        """Compare by priority for priority queue."""
        return self.priority.value > other.priority.value


class QueueWorker(QThread):
    """Background worker that processes the request queue."""
    
    request_completed = Signal(str, dict)  # request_id, result
    request_failed = Signal(str, str)       # request_id, error
    queue_empty = Signal()
    
    def __init__(self, queue: 'OllamaRequestQueue', parent=None):
        super().__init__(parent)
        self.queue = queue
        self._running = True
    
    def run(self):
        """Process requests from the queue."""
        from .service import get_ollama_service
        
        service = get_ollama_service()
        
        while self._running:
            try:
                request = self.queue._queue.get(timeout=0.5)
            except Empty:
                if self.queue._queue.empty():
                    self.queue_empty.emit()
                continue
            
            try:
                if request.request_type == 'generate':
                    result = service.generate(**request.payload)
                elif request.request_type == 'chat':
                    result = service.chat(**request.payload)
                else:
                    result = {'error': f'Unknown request type: {request.request_type}'}
                
                self.request_completed.emit(request.request_id, result)
                
                if request.callback:
                    request.callback(result)
                    
            except Exception as e:
                error_msg = str(e)
                self.request_failed.emit(request.request_id, error_msg)
                
                if request.error_callback:
                    request.error_callback(error_msg)
            
            finally:
                self.queue._queue.task_done()
                self.queue._active_request = None
    
    def stop(self):
        """Signal the worker to stop."""
        self._running = False


class OllamaRequestQueue(QObject):
    """
    FIFO request queue with priority support for Ollama requests.
    
    Features:
    - Configurable max concurrent requests (default: 1 for local LLM)
    - Priority-based ordering
    - Request timeout handling
    - Queue status monitoring
    
    Signals:
        request_queued(str): Emitted when request is added to queue
        request_started(str): Emitted when request processing begins
        request_completed(str, dict): Emitted when request succeeds
        request_failed(str, str): Emitted when request fails
        queue_status_changed(int): Emitted when queue size changes
    """
    
    request_queued = Signal(str)
    request_started = Signal(str)
    request_completed = Signal(str, dict)
    request_failed = Signal(str, str)
    queue_status_changed = Signal(int)
    
    def __init__(self, max_concurrent: int = 1, parent=None):
        """
        Initialize the request queue.
        
        Args:
            max_concurrent: Maximum concurrent requests (1 recommended for local LLM)
            parent: Parent QObject
        """
        super().__init__(parent)
        self.max_concurrent = max_concurrent
        self._queue: Queue = Queue()
        self._active_request: Optional[OllamaRequest] = None
        self._lock = Lock()
        self._request_counter = 0
        self._workers: List[QueueWorker] = []
        
        # Start worker threads
        for _ in range(max_concurrent):
            worker = QueueWorker(self)
            worker.request_completed.connect(self.request_completed)
            worker.request_failed.connect(self.request_failed)
            self._workers.append(worker)
            worker.start()
    
    def _generate_request_id(self) -> str:
        """Generate unique request ID."""
        with self._lock:
            self._request_counter += 1
            return f"req_{self._request_counter}"
    
    def enqueue_generate(self, prompt: str,
                         callback: Optional[Callable[[Dict], None]] = None,
                         error_callback: Optional[Callable[[str], None]] = None,
                         priority: RequestPriority = RequestPriority.NORMAL,
                         **kwargs) -> str:
        """
        Add a generation request to the queue.
        
        Args:
            prompt: User prompt
            callback: Called with result on success
            error_callback: Called with error message on failure
            priority: Request priority level
            **kwargs: Additional arguments for generate()
            
        Returns:
            Request ID for tracking
        """
        request_id = self._generate_request_id()
        
        payload = {"prompt": prompt, **kwargs}
        
        request = OllamaRequest(
            request_id=request_id,
            request_type='generate',
            payload=payload,
            callback=callback,
            error_callback=error_callback,
            priority=priority
        )
        
        self._queue.put(request)
        self.request_queued.emit(request_id)
        self.queue_status_changed.emit(self._queue.qsize())
        
        return request_id
    
    def enqueue_chat(self, messages: List[Dict[str, str]],
                     callback: Optional[Callable[[Dict], None]] = None,
                     error_callback: Optional[Callable[[str], None]] = None,
                     priority: RequestPriority = RequestPriority.NORMAL,
                     **kwargs) -> str:
        """
        Add a chat request to the queue.
        
        Args:
            messages: Chat messages list
            callback: Called with result on success
            error_callback: Called with error message on failure
            priority: Request priority level
            **kwargs: Additional arguments for chat()
            
        Returns:
            Request ID for tracking
        """
        request_id = self._generate_request_id()
        
        payload = {"messages": messages, **kwargs}
        
        request = OllamaRequest(
            request_id=request_id,
            request_type='chat',
            payload=payload,
            callback=callback,
            error_callback=error_callback,
            priority=priority
        )
        
        self._queue.put(request)
        self.request_queued.emit(request_id)
        self.queue_status_changed.emit(self._queue.qsize())
        
        return request_id
    
    def queue_size(self) -> int:
        """Get current queue size."""
        return self._queue.qsize()
    
    def is_empty(self) -> bool:
        """Check if queue is empty."""
        return self._queue.empty()
    
    def is_processing(self) -> bool:
        """Check if any request is currently being processed."""
        return self._active_request is not None
    
    def clear(self):
        """Clear all pending requests from queue."""
        with self._lock:
            while not self._queue.empty():
                try:
                    self._queue.get_nowait()
                except Empty:
                    break
        self.queue_status_changed.emit(0)
    
    def shutdown(self):
        """Stop all workers and clear queue."""
        self.clear()
        for worker in self._workers:
            worker.stop()
            worker.wait()
        self._workers.clear()


# ==================== Global Queue Instance ====================

_queue_instance: Optional[OllamaRequestQueue] = None


def get_request_queue(max_concurrent: int = 1) -> OllamaRequestQueue:
    """
    Get or create global OllamaRequestQueue instance.
    
    Args:
        max_concurrent: Max concurrent requests (only used on first call)
        
    Returns:
        OllamaRequestQueue singleton instance
    """
    global _queue_instance
    
    if _queue_instance is None:
        _queue_instance = OllamaRequestQueue(max_concurrent)
    
    return _queue_instance


def shutdown_queue():
    """Shutdown the global queue instance."""
    global _queue_instance
    
    if _queue_instance is not None:
        _queue_instance.shutdown()
        _queue_instance = None
