"""
PPE Detector using YOLOv8.
Detects safety equipment: helmets, vests, gloves, boots.
"""
import os
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Detection:
    """Single detection result."""
    label: str
    confidence: float
    bbox: Tuple[float, float, float, float]  # x1, y1, x2, y2
    is_violation: bool


@dataclass
class DetectionResult:
    """Complete detection result for an image."""
    detections: List[Detection]
    violations: List[Detection]
    image_path: str
    processed_at: str
    annotated_image: Optional[object] = None  # numpy array if available


class PPEDetector:
    """
    YOLOv8-based PPE detection for construction site safety.
    Detects: helmet, vest, no_helmet, no_vest, gloves, boots.
    """
    
    # Class labels for PPE detection
    # Mapping depends on the model used. This is for a typical PPE model.
    PPE_LABELS = {
        0: ("helmet", False),      # Has helmet - not a violation
        1: ("no_helmet", True),    # No helmet - violation
        2: ("vest", False),        # Has vest - not a violation
        3: ("no_vest", True),      # No vest - violation
        4: ("person", False),      # Person detection
        5: ("gloves", False),
        6: ("no_gloves", True),
        7: ("boots", False),
        8: ("no_boots", True),
    }
    
    def __init__(self, model_path: str = None, confidence_threshold: float = 0.5):
        """
        Initialize the PPE detector.
        
        Args:
            model_path: Path to YOLO model weights (uses default if None)
            confidence_threshold: Minimum confidence for detections
        """
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.model = None
        self._yolo_available = False
        
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check if ultralytics is available."""
        try:
            from ultralytics import YOLO
            self._yolo_available = True
        except ImportError:
            print("[PPEDetector] ultralytics not installed. Run: pip install ultralytics")
    
    def load_model(self) -> bool:
        """
        Load the YOLO model.
        
        Returns:
            True if successful
        """
        if not self._yolo_available:
            return False
        
        from ultralytics import YOLO
        
        try:
            if self.model_path and os.path.exists(self.model_path):
                # Load custom PPE model
                self.model = YOLO(self.model_path)
            else:
                # Use pretrained model (will download on first use)
                # For actual PPE detection, you'd want a fine-tuned model
                self.model = YOLO('yolov8n.pt')
                print("[PPEDetector] Using base YOLOv8n model. For better PPE detection, provide a fine-tuned model.")
            
            return True
        except Exception as e:
            print(f"[PPEDetector] Failed to load model: {e}")
            return False
    
    def detect(self, image_path: str, annotate: bool = True) -> DetectionResult:
        """
        Detect PPE in an image.
        
        Args:
            image_path: Path to the image file
            annotate: Whether to create annotated image
            
        Returns:
            DetectionResult with all detections and violations
        """
        if self.model is None:
            if not self.load_model():
                return DetectionResult(
                    detections=[],
                    violations=[],
                    image_path=image_path,
                    processed_at=datetime.now().isoformat()
                )
        
        try:
            # Run inference
            results = self.model(image_path, conf=self.confidence_threshold)
            
            detections = []
            violations = []
            
            for result in results:
                boxes = result.boxes
                
                for box in boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    bbox = tuple(box.xyxy[0].tolist())
                    
                    # Get label and violation status
                    if cls_id in self.PPE_LABELS:
                        label, is_violation = self.PPE_LABELS[cls_id]
                    else:
                        # For base YOLO model, only detect persons
                        label = result.names.get(cls_id, f"class_{cls_id}")
                        is_violation = False
                    
                    detection = Detection(
                        label=label,
                        confidence=conf,
                        bbox=bbox,
                        is_violation=is_violation
                    )
                    
                    detections.append(detection)
                    if is_violation:
                        violations.append(detection)
            
            # Get annotated image if requested
            annotated = None
            if annotate and results:
                annotated = results[0].plot()
            
            return DetectionResult(
                detections=detections,
                violations=violations,
                image_path=image_path,
                processed_at=datetime.now().isoformat(),
                annotated_image=annotated
            )
            
        except Exception as e:
            print(f"[PPEDetector] Detection failed: {e}")
            return DetectionResult(
                detections=[],
                violations=[],
                image_path=image_path,
                processed_at=datetime.now().isoformat()
            )
    
    def detect_batch(self, image_paths: List[str]) -> List[DetectionResult]:
        """
        Detect PPE in multiple images.
        
        Args:
            image_paths: List of image file paths
            
        Returns:
            List of DetectionResult objects
        """
        return [self.detect(path) for path in image_paths]
    
    def process_frame(self, frame) -> Tuple[object, List[Detection]]:
        """
        Process a single video frame (numpy array).
        
        Args:
            frame: OpenCV frame (numpy array)
            
        Returns:
            Tuple of (annotated_frame, violations_list)
        """
        if self.model is None:
            if not self.load_model():
                return frame, []
        
        try:
            results = self.model(frame, conf=self.confidence_threshold)
            
            violations = []
            for result in results:
                for box in result.boxes:
                    cls_id = int(box.cls[0])
                    if cls_id in self.PPE_LABELS:
                        label, is_violation = self.PPE_LABELS[cls_id]
                        if is_violation:
                            violations.append(Detection(
                                label=label,
                                confidence=float(box.conf[0]),
                                bbox=tuple(box.xyxy[0].tolist()),
                                is_violation=True
                            ))
            
            annotated = results[0].plot() if results else frame
            return annotated, violations
            
        except Exception as e:
            print(f"[PPEDetector] Frame processing failed: {e}")
            return frame, []


class MockPPEDetector:
    """
    Mock detector for testing without YOLO dependencies.
    Returns simulated detections.
    """
    
    def __init__(self, *args, **kwargs):
        pass
    
    def load_model(self) -> bool:
        return True
    
    def detect(self, image_path: str, annotate: bool = True) -> DetectionResult:
        """Return mock detection results."""
        import random
        
        # Simulate some detections
        detections = [
            Detection("helmet", 0.92, (100, 50, 200, 150), False),
            Detection("vest", 0.88, (80, 150, 220, 350), False),
        ]
        
        # Randomly add a violation
        if random.random() > 0.7:
            violation = Detection("no_helmet", 0.75, (300, 50, 400, 150), True)
            detections.append(violation)
            violations = [violation]
        else:
            violations = []
        
        return DetectionResult(
            detections=detections,
            violations=violations,
            image_path=image_path,
            processed_at=datetime.now().isoformat()
        )
