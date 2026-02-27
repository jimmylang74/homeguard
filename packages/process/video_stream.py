"""
Video Stream Handler - manages video frame capture and processing.
"""

import time
from threading import Thread
from typing import Callable, Optional

import cv2
import numpy as np
from loguru import logger

from packages.camera.onvif_client import ONVIFClient


class VideoStream:
    """Video stream handler for camera frames."""

    def __init__(self, onvif_client: ONVIFClient, fps: int = 5):
        self.onvif_client = onvif_client
        self.target_fps = fps
        self.frame_interval = 1.0 / fps
        
        self.current_frame: Optional[np.ndarray] = None
        self.is_running = False
        self.capture_thread: Optional[Thread] = None
        
        self.frame_callback: Optional[Callable[[np.ndarray], None]] = None

    def start(self) -> bool:
        """Start video capture."""
        if self.is_running:
            return True
        
        logger.info(f"Starting video stream at {self.target_fps} FPS")
        self.is_running = True
        self.capture_thread = Thread(target=self._capture_loop, daemon=True)
        self.capture_thread.start()
        
        return True

    def stop(self) -> None:
        """Stop video capture."""
        self.is_running = False
        
        if self.capture_thread:
            self.capture_thread.join(timeout=2.0)
            self.capture_thread = None
        
        logger.info("Video stream stopped")

    def _capture_loop(self) -> None:
        """Continuous capture loop."""
        last_capture = 0.0
        
        while self.is_running:
            current_time = time.time()
            
            if current_time - last_capture >= self.frame_interval:
                frame = self._capture_frame()
                
                if frame is not None:
                    self.current_frame = frame
                    
                    if self.frame_callback:
                        self.frame_callback(frame)
                
                last_capture = current_time
            else:
                time.sleep(0.01)

    def _capture_frame(self) -> Optional[np.ndarray]:
        """Capture single frame from camera."""
        frame = self.onvif_client.get_snapshot()
        
        if frame is not None:
            return frame
        
        return None

    def get_frame(self) -> Optional[np.ndarray]:
        """Get current frame."""
        return self.current_frame

    def set_fps(self, fps: int) -> None:
        """Set target FPS."""
        self.target_fps = max(1, min(30, fps))
        self.frame_interval = 1.0 / self.target_fps

    def set_callback(self, callback: Callable[[np.ndarray], None]) -> None:
        """Set frame callback."""
        self.frame_callback = callback


class StreamProcessor:
    """Processes video streams with various transformations."""

    @staticmethod
    def resize(frame: np.ndarray, width: int, height: int) -> np.ndarray:
        """Resize frame."""
        return cv2.resize(frame, (width, height))

    @staticmethod
    def normalize(frame: np.ndarray) -> np.ndarray:
        """Normalize frame values."""
        return frame.astype(np.float32) / 255.0

    @staticmethod
    def denormalize(frame: np.ndarray) -> np.ndarray:
        """Denormalize frame values."""
        return (frame * 255.0).astype(np.uint8)

    @staticmethod
    def rotate(frame: np.ndarray, angle: int) -> np.ndarray:
        """Rotate frame by angle."""
        h, w = frame.shape[:2]
        center = (w // 2, h // 2)
        matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        return cv2.warpAffine(frame, matrix, (w, h))

    @staticmethod
    def flip(frame: np.ndarray, horizontal: bool = True) -> np.ndarray:
        """Flip frame."""
        return cv2.flip(frame, 1 if horizontal else 0)
