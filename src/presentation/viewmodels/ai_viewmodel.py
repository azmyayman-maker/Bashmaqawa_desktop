from PySide6.QtCore import Signal, Slot
from PySide6.QtGui import QImage, QPixmap
from src.presentation.viewmodels.base_viewmodel import BaseViewModel
from src.app.container import container
import cv2

class AIViewModel(BaseViewModel):
    # Chat Signals
    message_received = Signal(str, str) # sender, message
    
    # Vision Signals
    frame_updated = Signal(QPixmap)
    violation_alert = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.rag_service = container.resolve('RAGService')
        self.vision_service = container.resolve('VisionService')
        
        self.setup_connections()
        self._is_vision_active = False

    def setup_connections(self):
        # RAG
        self.rag_service.response_ready.connect(self.on_rag_response)
        self.rag_service.error_occurred.connect(lambda e: self.message_received.emit("System", f"Error: {e}"))
        
        # Vision
        self.vision_service.frame_processed.connect(self.on_frame_processed)

    # --- Chat Logic ---
    def send_message(self, text):
        self.message_received.emit("Me", text)
        self.is_busy = True
        self.rag_service.ask(text)

    def on_rag_response(self, result):
        self.is_busy = False
        if result['success']:
            self.message_received.emit("AI", result['answer'])
        else:
            self.message_received.emit("AI", "Sorry, I couldn't find an answer.")

    # --- Vision Logic ---
    def toggle_camera(self):
        if self._is_vision_active:
            self.vision_service.stop()
            self._is_vision_active = False
        else:
            self.vision_service.start_camera()
            self._is_vision_active = True
        
        self.notify("is_vision_active", self._is_vision_active)

    def on_frame_processed(self, frame, violations):
        # Convert OpenCV frame to QPixmap
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        q_img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        self.frame_updated.emit(QPixmap.fromImage(q_img))
        
        if violations:
            self.violation_alert.emit(f"⚠️ {len(violations)} Safety Violations Detected!")
