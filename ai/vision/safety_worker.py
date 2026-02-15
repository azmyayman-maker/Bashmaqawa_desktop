"""
Safety Worker - QThread for async PPE detection.
Processes images and video feeds without blocking the UI.
"""
from PySide6.QtCore import QThread, Signal, QMutex
from typing import List, Optional
import os


class SafetyWorker(QThread):
    """
    QThread worker for asynchronous PPE detection.
    Supports both images and video streams.
    """
    
    # Signals for communication with UI
    detection_complete = Signal(object)  # Emits DetectionResult
    frame_processed = Signal(object, list)  # Emits (annotated_frame, violations)
    progress = Signal(int)  # Progress percentage
    error_occurred = Signal(str)
    finished_all = Signal(int, int)  # (total_processed, total_violations)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.detector = None
        self._source = None
        self._source_type = None  # 'image', 'images', 'video', 'camera'
        self._running = False
        self._mutex = QMutex()
    
    def set_source(self, source, source_type: str = 'auto'):
        """
        Set the source for detection.
        
        Args:
            source: Image path, list of paths, video path, or camera index
            source_type: 'image', 'images', 'video', 'camera', or 'auto'
        """
        self._source = source
        
        if source_type == 'auto':
            if isinstance(source, list):
                self._source_type = 'images'
            elif isinstance(source, int):
                self._source_type = 'camera'
            elif source.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                self._source_type = 'video'
            else:
                self._source_type = 'image'
        else:
            self._source_type = source_type
    
    def run(self):
        """Execute detection based on source type."""
        self._running = True
        
        # Lazy load detector
        if self.detector is None:
            from .detector import PPEDetector
            self.detector = PPEDetector()
            if not self.detector.load_model():
                self.error_occurred.emit("Failed to load PPE detection model")
                return
        
        try:
            if self._source_type == 'image':
                self._process_image()
            elif self._source_type == 'images':
                self._process_images()
            elif self._source_type == 'video':
                self._process_video()
            elif self._source_type == 'camera':
                self._process_camera()
        except Exception as e:
            self.error_occurred.emit(str(e))
    
    def stop(self):
        """Stop processing."""
        self._mutex.lock()
        self._running = False
        self._mutex.unlock()
    
    def _is_running(self) -> bool:
        """Thread-safe check if still running."""
        self._mutex.lock()
        running = self._running
        self._mutex.unlock()
        return running
    
    def _process_image(self):
        """Process a single image."""
        result = self.detector.detect(self._source)
        self.detection_complete.emit(result)
        self.finished_all.emit(1, len(result.violations))
    
    def _process_images(self):
        """Process multiple images."""
        total = len(self._source)
        total_violations = 0
        
        for i, path in enumerate(self._source):
            if not self._is_running():
                break
            
            result = self.detector.detect(path)
            self.detection_complete.emit(result)
            total_violations += len(result.violations)
            
            self.progress.emit(int((i + 1) / total * 100))
        
        self.finished_all.emit(len(self._source), total_violations)
    
    def _process_video(self):
        """Process a video file."""
        try:
            import cv2
        except ImportError:
            self.error_occurred.emit("OpenCV not installed. Run: pip install opencv-python")
            return
        
        cap = cv2.VideoCapture(self._source)
        if not cap.isOpened():
            self.error_occurred.emit(f"Failed to open video: {self._source}")
            return
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frame_count = 0
        total_violations = 0
        
        # Process every nth frame for performance
        skip_frames = 5
        
        while self._is_running():
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            
            if frame_count % skip_frames == 0:
                annotated, violations = self.detector.process_frame(frame)
                total_violations += len(violations)
                self.frame_processed.emit(annotated, violations)
                
                if total_frames > 0:
                    self.progress.emit(int(frame_count / total_frames * 100))
        
        cap.release()
        self.finished_all.emit(frame_count // skip_frames, total_violations)
    
    def _process_camera(self):
        """Process live camera feed."""
        try:
            import cv2
        except ImportError:
            self.error_occurred.emit("OpenCV not installed. Run: pip install opencv-python")
            return
        
        camera_index = self._source if isinstance(self._source, int) else 0
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            self.error_occurred.emit(f"Failed to open camera: {camera_index}")
            return
        
        frame_count = 0
        total_violations = 0
        
        while self._is_running():
            ret, frame = cap.read()
            if not ret:
                continue
            
            annotated, violations = self.detector.process_frame(frame)
            total_violations += len(violations)
            self.frame_processed.emit(annotated, violations)
            frame_count += 1
        
        cap.release()
        self.finished_all.emit(frame_count, total_violations)


class SafetyAnalyzer:
    """
    High-level API for safety analysis.
    Manages detection workers and aggregates results.
    """
    
    def __init__(self):
        self.workers: List[SafetyWorker] = []
        self.results = []
    
    def analyze_images(self, image_paths: List[str], 
                       on_result=None, on_complete=None, on_error=None) -> SafetyWorker:
        """
        Analyze multiple images asynchronously.
        
        Args:
            image_paths: List of image file paths
            on_result: Callback for each result (DetectionResult)
            on_complete: Callback when all done (total, violations)
            on_error: Callback on error (error_message)
            
        Returns:
            SafetyWorker instance
        """
        worker = SafetyWorker()
        worker.set_source(image_paths, 'images')
        
        if on_result:
            worker.detection_complete.connect(on_result)
        if on_complete:
            worker.finished_all.connect(on_complete)
        if on_error:
            worker.error_occurred.connect(on_error)
        
        self.workers.append(worker)
        worker.start()
        return worker
    
    def analyze_video(self, video_path: str,
                      on_frame=None, on_complete=None, on_error=None) -> SafetyWorker:
        """
        Analyze a video file asynchronously.
        
        Args:
            video_path: Path to video file
            on_frame: Callback for each frame (annotated_frame, violations)
            on_complete: Callback when done (total_frames, total_violations)
            on_error: Callback on error
            
        Returns:
            SafetyWorker instance
        """
        worker = SafetyWorker()
        worker.set_source(video_path, 'video')
        
        if on_frame:
            worker.frame_processed.connect(on_frame)
        if on_complete:
            worker.finished_all.connect(on_complete)
        if on_error:
            worker.error_occurred.connect(on_error)
        
        self.workers.append(worker)
        worker.start()
        return worker
    
    def start_camera(self, camera_index: int = 0,
                     on_frame=None, on_error=None) -> SafetyWorker:
        """
        Start live camera analysis.
        
        Args:
            camera_index: Camera device index
            on_frame: Callback for each frame
            on_error: Callback on error
            
        Returns:
            SafetyWorker instance (call stop() to end)
        """
        worker = SafetyWorker()
        worker.set_source(camera_index, 'camera')
        
        if on_frame:
            worker.frame_processed.connect(on_frame)
        if on_error:
            worker.error_occurred.connect(on_error)
        
        self.workers.append(worker)
        worker.start()
        return worker
    
    def stop_all(self):
        """Stop all running workers."""
        for worker in self.workers:
            worker.stop()
            worker.wait()
        self.workers.clear()
