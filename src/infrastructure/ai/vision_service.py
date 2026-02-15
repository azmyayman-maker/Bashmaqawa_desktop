from PySide6.QtCore import QObject, Signal
from ai.vision.safety_worker import SafetyAnalyzer
from src.app.container import container

class VisionService(QObject):
    """
    Service for AI Vision (Safety Monitoring).
    Wraps ai.vision.safety_worker.
    """
    frame_processed = Signal(object, list) # frame, violations
    stats_updated = Signal(int, int) # processed, violations
    error_occurred = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.analyzer = SafetyAnalyzer()
        self.current_worker = None

    def start_camera(self, camera_index=0):
        self.stop()
        self.current_worker = self.analyzer.start_camera(
            camera_index=camera_index,
            on_frame=self.frame_processed.emit,
            on_error=self.error_occurred.emit
        )
        # We can also connect finished_all if needed
        self.current_worker.finished_all.connect(self.stats_updated.emit)

    def analyze_video(self, video_path):
        self.stop()
        self.current_worker = self.analyzer.analyze_video(
            video_path=video_path,
            on_frame=self.frame_processed.emit,
            on_error=self.error_occurred.emit,
            on_complete=self.stats_updated.emit
        )

    def stop(self):
        if self.current_worker:
            self.current_worker.stop()
            self.analyzer.stop_all()
            self.current_worker = None

container.register('VisionService', VisionService())
