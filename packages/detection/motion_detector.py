"""
Motion Detector using frame differencing.
"""

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
from loguru import logger


@dataclass
class MotionResult:
    """Motion detection result."""
    has_motion: bool
    motion_regions: list[tuple[int, int, int, int]]
    motion_ratio: float


class MotionDetector:
    """Motion detector using frame differencing."""

    def __init__(self, threshold: int = 30, min_area: int = 500):
        self.threshold = threshold
        self.min_area = min_area
        self.previous_frame: Optional[np.ndarray] = None
        self.initialized = False

    def initialize(self) -> None:
        """Initialize motion detector."""
        self.previous_frame = None
        self.initialized = True

    def detect(self, frame: np.ndarray) -> MotionResult:
        """Detect motion in frame.
        
        Args:
            frame: Input image frame
            
        Returns:
            MotionResult with detection info
        """
        if not self.initialized:
            self.initialize()
        
        if self.previous_frame is None:
            self.previous_frame = self._preprocess(frame)
            return MotionResult(
                has_motion=False,
                motion_regions=[],
                motion_ratio=0.0
            )
        
        current = self._preprocess(frame)
        
        diff = cv2.absdiff(current, self.previous_frame)
        
        _, thresh = cv2.threshold(diff, self.threshold, 255, cv2.THRESH_BINARY)
        
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        regions = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area >= self.min_area:
                x, y, w, h = cv2.boundingRect(contour)
                regions.append((x, y, x + w, y + h))
        
        total_pixels = frame.shape[0] * frame.shape[1]
        motion_pixels = sum((r[2] - r[0]) * (r[3] - r[1]) for r in regions)
        motion_ratio = motion_pixels / total_pixels if total_pixels > 0 else 0.0
        
        has_motion = len(regions) > 0 and motion_ratio > 0.001
        
        self.previous_frame = current
        
        return MotionResult(
            has_motion=has_motion,
            motion_regions=regions,
            motion_ratio=motion_ratio
        )

    def _preprocess(self, frame: np.ndarray) -> np.ndarray:
        """Preprocess frame for motion detection."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        gray = cv2.GaussianBlur(gray, (21, 21), 0)
        
        return gray

    def reset(self) -> None:
        """Reset motion detector state."""
        self.previous_frame = None

    def set_threshold(self, threshold: int) -> None:
        """Set detection threshold."""
        self.threshold = max(1, min(255, threshold))

    def set_min_area(self, min_area: int) -> None:
        """Set minimum motion area."""
        self.min_area = max(100, min_area)
