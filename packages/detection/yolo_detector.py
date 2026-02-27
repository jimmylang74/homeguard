"""
YOLOv8 Object Detector for person detection.
"""

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
from loguru import logger

from ultralytics import YOLO


@dataclass
class Detection:
    """Object detection result."""
    class_id: int
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]
    center: tuple[int, int]


class YOLODetector:
    """YOLOv8 object detector."""

    PERSON_CLASS_ID = 0

    def __init__(self, model_name: str = "yolov8n.pt", confidence: float = 0.5):
        self.confidence = confidence
        self.model = None
        self.model_name = model_name
        self._initialized = False

    def initialize(self) -> bool:
        """Initialize YOLO model."""
        if self._initialized:
            return True
        
        try:
            logger.info(f"Loading YOLO model: {self.model_name}")
            self.model = YOLO(self.model_name)
            self._initialized = True
            logger.info("YOLO model loaded successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            return False

    def detect(self, frame: np.ndarray) -> list[Detection]:
        """Detect objects in frame.
        
        Args:
            frame: Input image frame
            
        Returns:
            List of Detection objects
        """
        if not self._initialized:
            if not self.initialize():
                return []
        
        try:
            results = self.model(frame, conf=self.confidence, verbose=False)
            
            detections = []
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    class_id = int(box.cls[0])
                    if class_id != self.PERSON_CLASS_ID:
                        continue
                    
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = float(box.conf[0])
                    
                    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2
                    
                    detection = Detection(
                        class_id=class_id,
                        class_name="person",
                        confidence=confidence,
                        bbox=(x1, y1, x2, y2),
                        center=(center_x, center_y)
                    )
                    detections.append(detection)
            
            return detections
        except Exception as e:
            logger.error(f"Detection failed: {e}")
            return []

    def detect_persons(self, frame: np.ndarray) -> list[Detection]:
        """Detect only person objects."""
        return self.detect(frame)

    def get_largest_person(self, frame: np.ndarray) -> Optional[Detection]:
        """Get the largest person detection."""
        persons = self.detect_persons(frame)
        
        if not persons:
            return None
        
        return max(persons, key=lambda d: (d.bbox[2] - d.bbox[0]) * (d.bbox[3] - d.bbox[1]))
