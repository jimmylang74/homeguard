"""
Face Detector for frontal face detection.
"""

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
from loguru import logger


@dataclass
class FaceDetection:
    """Face detection result."""
    bbox: tuple[int, int, int, int]
    confidence: float
    is_frontal: bool
    landmarks: Optional[dict] = None


class FaceDetector:
    """Face detector using OpenCV DNN or MediaPipe."""

    def __init__(self, confidence: float = 0.7, min_face_size: int = 80):
        self.confidence = confidence
        self.min_face_size = min_face_size
        self.face_net = None
        self._initialized = False
        
        self.frontal_threshold_yaw = 30
        self.frontal_threshold_pitch = 30

    def initialize(self) -> bool:
        """Initialize face detector."""
        if self._initialized:
            return True
        
        try:
            logger.info("Initializing face detector")
            
            prototxt = "/etc/opencv4face/detectorarchitecture.txt"
            weights = "/etc/opencv4face/face detection.caffemodel"
            
            try:
                self.face_net = cv2.dnn.readNetFromCaffe(prototxt, weights)
            except Exception:
                logger.debug("OpenCV DNN face detector not available, using fallback")
                self.face_net = None
            
            self._initialized = True
            logger.info("Face detector initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize face detector: {e}")
            return False

    def detect(self, frame: np.ndarray) -> list[FaceDetection]:
        """Detect faces in frame.
        
        Args:
            frame: Input image frame
            
        Returns:
            List of FaceDetection objects
        """
        if not self._initialized:
            if not self.initialize():
                return []
        
        if self.face_net is not None:
            return self._detect_opencv(frame)
        else:
            return self._detect_simple(frame)

    def _detect_opencv(self, frame: np.ndarray) -> list[FaceDetection]:
        """Detect faces using OpenCV DNN."""
        h, w = frame.shape[:2]
        
        blob = cv2.dnn.blobFromImage(
            cv2.resize(frame, (300, 300)),
            1.0, (300, 300), (104.0, 177.0, 123.0)
        )
        
        self.face_net.setInput(blob)
        detections = self.face_net.forward()
        
        faces = []
        for i in range(detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            
            if confidence < self.confidence:
                continue
            
            box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
            x1, y1, x2, y2 = box.astype(int)
            
            face_w = x2 - x1
            face_h = y2 - y1
            
            if face_w < self.min_face_size or face_h < self.min_face_size:
                continue
            
            is_frontal = self._check_frontal(frame, x1, y1, x2, y2)
            
            faces.append(FaceDetection(
                bbox=(x1, y1, x2, y2),
                confidence=confidence,
                is_frontal=is_frontal
            ))
        
        return faces

    def _detect_simple(self, frame: np.ndarray) -> list[FaceDetection]:
        """Simple face detection fallback using Haar cascade."""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            )
            
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(self.min_face_size, self.min_face_size)
            )
            
            results = []
            for x, y, w, h in faces:
                results.append(FaceDetection(
                    bbox=(x, y, x + w, y + h),
                    confidence=0.8,
                    is_frontal=True
                ))
            
            return results
        except Exception as e:
            logger.error(f"Simple face detection failed: {e}")
            return []

    def _check_frontal(self, frame: np.ndarray, x1: int, y1: int, x2: int, y2: int) -> bool:
        """Check if face is frontal."""
        face_roi = frame[y1:y2, x1:x2]
        
        if face_roi.size == 0:
            return False
        
        gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
        
        h, w = gray.shape
        
        left_half = gray[:, :w//2]
        right_half = gray[:, w//2:]
        
        left_mean = np.mean(left_half)
        right_mean = np.mean(right_half)
        
        symmetry = abs(left_mean - right_mean) / max(left_mean, right_mean, 1)
        
        is_frontal = symmetry < 0.3
        
        return is_frontal

    def get_frontal_faces(self, frame: np.ndarray) -> list[FaceDetection]:
        """Get only frontal faces."""
        faces = self.detect(frame)
        return [f for f in faces if f.is_frontal]

    def extract_face_image(self, frame: np.ndarray, face: FaceDetection) -> Optional[np.ndarray]:
        """Extract face image from frame."""
        x1, y1, x2, y2 = face.bbox
        
        if x1 < 0 or y1 < 0 or x2 > frame.shape[1] or y2 > frame.shape[0]:
            return None
        
        return frame[y1:y2, x1:x2].copy()
