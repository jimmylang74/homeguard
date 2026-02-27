"""
Face Capture Service - handles capturing and saving face images.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
from loguru import logger

from packages.detection.face_detector import FaceDetection


class FaceCaptureService:
    """Service for capturing face images."""

    def __init__(
        self,
        output_dir: str,
        save_original: bool = True,
        max_faces_per_event: int = 10
    ):
        self.output_dir = Path(output_dir)
        self.save_original = save_original
        self.max_faces_per_event = max_faces_per_event
        
        self.captured_faces: dict[str, int] = {}

    def capture_faces(
        self,
        camera_id: str,
        frame: np.ndarray,
        faces: list[FaceDetection],
        min_size: int = 80
    ) -> list[str]:
        """Capture face images from frame.
        
        Args:
            camera_id: Camera identifier
            frame: Source frame
            faces: Detected faces
            min_size: Minimum face size
            
        Returns:
            List of saved file paths
        """
        if not faces:
            return []
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        today = datetime.now().strftime("%Y-%m-%d")
        date_dir = self.output_dir / today
        date_dir.mkdir(exist_ok=True)
        
        if camera_id not in self.captured_faces:
            self.captured_faces[camera_id] = 0
        
        saved_paths = []
        face_count = 0
        
        for face in faces:
            if face_count >= self.max_faces_per_event:
                break
            
            x1, y1, x2, y2 = face.bbox
            
            face_w = x2 - x1
            face_h = y2 - y1
            
            if face_w < min_size or face_h < min_size:
                continue
            
            if not self._is_valid_face(frame, face):
                continue
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.captured_faces[camera_id] += 1
            face_index = self.captured_faces[camera_id]
            
            filename = f"{camera_id}_{timestamp}_face_{face_index}.jpg"
            filepath = date_dir / filename
            
            face_image = frame[y1:y2, x1:x2].copy()
            
            success = cv2.imwrite(str(filepath), face_image, [cv2.IMWRITE_JPEG_QUALITY, 95])
            
            if success:
                saved_paths.append(str(filepath))
                face_count += 1
                
                logger.info(f"Captured face: {filepath}")
        
        return saved_paths

    def _is_valid_face(self, frame: np.ndarray, face: FaceDetection) -> bool:
        """Validate face detection."""
        x1, y1, x2, y2 = face.bbox
        
        if x1 < 0 or y1 < 0 or x2 > frame.shape[1] or y2 > frame.shape[0]:
            return False
        
        if face.bbox[2] - face.bbox[0] < 40:
            return False
        
        return True

    def save_face_with_original(
        self,
        camera_id: str,
        frame: np.ndarray,
        face: FaceDetection,
        detection_index: int
    ) -> Optional[str]:
        """Save face with original frame marked."""
        if not self.save_original:
            return None
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        today = datetime.now().strftime("%Y-%m-%d")
        date_dir = self.output_dir / today
        date_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        filename = f"{camera_id}_{timestamp}_original_{detection_index}.jpg"
        filepath = date_dir / filename
        
        result = frame.copy()
        
        x1, y1, x2, y2 = face.bbox
        color = (0, 255, 0) if face.is_frontal else (0, 165, 255)
        cv2.rectangle(result, (x1, y1), (x2, y2), color, 2)
        
        label = "frontal" if face.is_frontal else "profile"
        cv2.putText(result, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        cv2.imwrite(str(filepath), result, [cv2.IMWRITE_JPEG_QUALITY, 90])
        
        return str(filepath)

    def get_capture_count(self, camera_id: str) -> int:
        """Get total face capture count for a camera."""
        return self.captured_faces.get(camera_id, 0)

    def reset_count(self, camera_id: str) -> None:
        """Reset capture count for a camera."""
        self.captured_faces[camera_id] = 0

    def cleanup_old_files(self, days: int = 30) -> int:
        """Remove face images older than specified days."""
        import time
        
        cutoff_time = time.time() - (days * 24 * 3600)
        
        removed_count = 0
        
        for filepath in self.output_dir.rglob("*.jpg"):
            if filepath.stat().st_mtime < cutoff_time:
                filepath.unlink()
                removed_count += 1
        
        logger.info(f"Cleaned up {removed_count} old face images")
        
        return removed_count
