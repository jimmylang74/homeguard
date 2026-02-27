"""
Overlay Renderer - draws bounding boxes and annotations on video frames.
"""

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
from loguru import logger

from packages.detection.yolo_detector import Detection
from packages.detection.face_detector import FaceDetection
from packages.core.pipeline import RecognizedFace


@dataclass
class RenderOptions:
    """Rendering options for overlay."""
    person_color: tuple[int, int, int] = (0, 0, 255)
    person_thickness: int = 2
    face_color: tuple[int, int, int] = (0, 255, 0)
    unknown_face_color: tuple[int, int, int] = (0, 165, 255)  # Orange for unknown
    recognized_face_color: tuple[int, int, int] = (0, 255, 255)  # Yellow for recognized
    face_thickness: int = 2
    show_confidence: bool = True
    show_label: bool = True
    font_scale: float = 0.5


class OverlayRenderer:
    """Renders detection overlays on video frames."""

    def __init__(self, options: RenderOptions = None):
        self.options = options or RenderOptions()
        self.font = cv2.FONT_HERSHEY_SIMPLEX

    def render_person_boxes(self, frame: np.ndarray, detections: list[Detection]) -> np.ndarray:
        """Render person bounding boxes."""
        result = frame.copy()
        
        for detection in detections:
            x1, y1, x2, y2 = detection.bbox
            
            cv2.rectangle(
                result,
                (x1, y1),
                (x2, y2),
                self.options.person_color,
                self.options.person_thickness
            )
            
            if self.options.show_label:
                label = f"person: {detection.confidence:.2f}"
                
                label_size, _ = cv2.getTextSize(label, self.font, self.options.font_scale, 1)
                
                cv2.rectangle(
                    result,
                    (x1, y1 - label_size[1] - 10),
                    (x1 + label_size[0], y1),
                    self.options.person_color,
                    -1
                )
                
                cv2.putText(
                    result,
                    label,
                    (x1, y1 - 5),
                    self.font,
                    self.options.font_scale,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA
                )
        
        return result

    def render_face_boxes(self, frame: np.ndarray, faces: list[FaceDetection]) -> np.ndarray:
        """Render face bounding boxes."""
        result = frame.copy()
        
        for face in faces:
            x1, y1, x2, y2 = face.bbox
            
            color = self.options.face_color if face.is_frontal else (0, 165, 255)
            
            cv2.rectangle(
                result,
                (x1, y1),
                (x2, y2),
                color,
                self.options.face_thickness
            )
            
            if self.options.show_label:
                label = f"face: {face.confidence:.2f}"
                if face.is_frontal:
                    label += " (frontal)"
                
                cv2.putText(
                    result,
                    label,
                    (x1, y1 - 5),
                    self.font,
                    self.options.font_scale,
                    color,
                    1,
                    cv2.LINE_AA
                )
        
        return result

    def render_recognized_faces(
        self, 
        frame: np.ndarray, 
        recognized_faces: list[RecognizedFace]
    ) -> np.ndarray:
        """Render recognized face bounding boxes with names."""
        result = frame.copy()
        
        for face in recognized_faces:
            x1, y1, x2, y2 = face.bbox
            
            # Use yellow for recognized faces
            color = self.options.recognized_face_color
            
            # Draw rectangle
            cv2.rectangle(
                result,
                (x1, y1),
                (x2, y2),
                color,
                self.options.face_thickness
            )
            
            # Draw name label
            label = face.name
            
            if self.options.show_confidence:
                label += f" ({face.distance:.2f})"
            
            # Get text size for background
            (label_w, label_h), baseline = cv2.getTextSize(
                label, 
                self.font, 
                self.options.font_scale, 
                1
            )
            
            # Draw label background
            cv2.rectangle(
                result,
                (x1, y1 - label_h - 15),
                (x1 + label_w + 10, y1),
                color,
                -1
            )
            
            # Draw label text
            cv2.putText(
                result,
                label,
                (x1 + 5, y1 - 5),
                self.font,
                self.options.font_scale,
                (0, 0, 0),  # Black text
                1,
                cv2.LINE_AA
            )
        
        return result

    def render_motion_regions(self, frame: np.ndarray, regions: list[tuple[int, int, int, int]]) -> np.ndarray:
        """Render motion detection regions."""
        result = frame.copy()
        
        for x1, y1, x2, y2 in regions:
            cv2.rectangle(
                result,
                (x1, y1),
                (x2, y2),
                (255, 0, 0),
                1
            )
        
        return result

    def render_info(self, frame: np.ndarray, info: dict) -> np.ndarray:
        """Render informational overlay."""
        result = frame.copy()
        
        y_offset = 30
        
        for key, value in info.items():
            text = f"{key}: {value}"
            
            cv2.putText(
                result,
                text,
                (10, y_offset),
                self.font,
                self.options.font_scale,
                (255, 255, 255),
                1,
                cv2.LINE_AA
            )
            
            y_offset += 25
        
        return result

    def render_timestamp(self, frame: np.ndarray) -> np.ndarray:
        """Render timestamp on frame."""
        from datetime import datetime
        
        result = frame.copy()
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        cv2.putText(
            result,
            timestamp,
            (10, frame.shape[0] - 10),
            self.font,
            self.options.font_scale,
            (255, 255, 255),
            1,
            cv2.LINE_AA
        )
        
        return result

    def render_all(
        self,
        frame: np.ndarray,
        persons: list[Detection] = None,
        faces: list[FaceDetection] = None,
        recognized_faces: list[RecognizedFace] = None,
        motion_regions: list[tuple[int, int, int, int]] = None,
        info: dict = None
    ) -> np.ndarray:
        """Render all overlays on frame."""
        result = frame.copy()
        
        if motion_regions:
            result = self.render_motion_regions(result, motion_regions)
        
        if persons:
            result = self.render_person_boxes(result, persons)
        
        if faces and not recognized_faces:
            # Only render basic face boxes if no recognized faces
            result = self.render_face_boxes(result, faces)
        
        if recognized_faces:
            # Render recognized faces with names (replaces face boxes)
            result = self.render_recognized_faces(result, recognized_faces)
        
        result = self.render_timestamp(result)
        
        if info:
            result = self.render_info(result, info)
        
        return result
