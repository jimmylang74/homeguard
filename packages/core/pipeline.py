"""
Detection Pipeline - orchestrates detection, tracking, and capture.
"""

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from loguru import logger

from packages.camera.ptz_controller import PTZController, TargetPosition
from packages.detection.face_detector import FaceDetector, FaceDetection
from packages.detection.face_processor import FaceProcessor
from packages.detection.motion_detector import MotionDetector, MotionResult
from packages.detection.yolo_detector import YOLODetector, Detection
from packages.process.overlay_renderer import OverlayRenderer
from packages.process.tracking import TargetTracker
from packages.storage.face_capture_service import FaceCaptureService
from packages.storage.face_database import FaceDatabase
from packages.storage.recording_service import RecordingService


@dataclass
class RecognizedFace:
    """Face with recognition result."""
    bbox: tuple[int, int, int, int]
    confidence: float
    is_frontal: bool
    name: str
    distance: float
    landmarks: Optional[dict] = None


@dataclass
class PipelineResult:
    """Result from detection pipeline."""
    frame: np.ndarray
    persons: list[Detection]
    faces: list[FaceDetection]
    motion: Optional[MotionResult]
    has_persons: bool
    has_frontal_faces: bool
    recording_active: bool
    recognized_faces: list[RecognizedFace] = field(default_factory=list)


class DetectionPipeline:
    """Main detection pipeline for processing video frames."""

    def __init__(
        self,
        camera_id: str,
        yolo_detector: YOLODetector,
        face_detector: FaceDetector,
        motion_detector: Optional[MotionDetector] = None,
        ptz_controller: Optional[PTZController] = None,
        overlay_renderer: Optional[OverlayRenderer] = None,
        recording_service: Optional[RecordingService] = None,
        face_capture_service: Optional[FaceCaptureService] = None,
        face_database: Optional[FaceDatabase] = None,
        track_enabled: bool = True
    ):
        self.camera_id = camera_id
        
        self.yolo_detector = yolo_detector
        self.face_detector = face_detector
        self.motion_detector = motion_detector
        self.ptz_controller = ptz_controller
        self.overlay_renderer = overlay_renderer or OverlayRenderer()
        self.recording_service = recording_service
        self.face_capture_service = face_capture_service
        self.face_database = face_database
        
        # Face recognition
        self.face_processor = FaceProcessor()
        self._known_embeddings: list[np.ndarray] = []
        self._known_names: list[str] = []
        
        # Load known faces from database
        if self.face_database:
            self._load_known_faces()
        
        self.tracker = TargetTracker() if track_enabled else None
        
        self.person_confidence_threshold = 0.5
        self.face_confidence_threshold = 0.7
        
        self.is_recording = False
        self.last_person_time = 0.0
        self.recording_cooldown = 5.0
    
    def _load_known_faces(self) -> None:
        """Load known faces from database."""
        try:
            self._known_embeddings, self._known_names = self.face_database.get_all_embeddings()
            logger.info(f"Loaded {len(self._known_embeddings)} known faces from database")
        except Exception as e:
            logger.error(f"Failed to load known faces: {e}")
    
    def reload_faces(self) -> None:
        """Reload known faces from database."""
        self._load_known_faces()

    def _recognize_faces(
        self, 
        frame: np.ndarray, 
        frontal_faces: list[FaceDetection]
    ) -> list[RecognizedFace]:
        """Recognize faces against known faces database."""
        recognized = []
        
        for face in frontal_faces:
            # Extract face image
            face_image = self.face_processor.extract_face_from_bbox(frame, face.bbox)
            
            if face_image is None:
                continue
            
            # Extract embedding
            embedding = self.face_processor.extract_face_embedding(face_image)
            
            if embedding is None:
                continue
            
            # Find best match
            name, distance = self.face_processor.find_best_match(
                embedding, 
                self._known_embeddings, 
                self._known_names
            )
            
            if name is not None:
                recognized.append(RecognizedFace(
                    bbox=face.bbox,
                    confidence=face.confidence,
                    is_frontal=face.is_frontal,
                    name=name,
                    distance=distance,
                    landmarks=face.landmarks
                ))
                logger.debug(f"Recognized face: {name} (distance: {distance:.3f})")
        
        return recognized

    def process_frame(self, frame: np.ndarray) -> PipelineResult:
        """Process a single frame through the detection pipeline."""
        h, w = frame.shape[:2]
        
        if self.ptz_controller:
            self.ptz_controller.update_frame_size(w, h)
        
        motion_result = None
        if self.motion_detector:
            motion_result = self.motion_detector.detect(frame)
        
        persons = self.yolo_detector.detect_persons(frame)
        
        if self.tracker and persons:
            tracklets = self.tracker.update(persons)
            if tracklets:
                largest = max(tracklets, key=lambda t: 
                    (t.detection.bbox[2] - t.detection.bbox[0]) * 
                    (t.detection.bbox[3] - t.detection.bbox[1])
                )
                self._handle_tracking(largest.detection)
        
        faces = []
        frontal_faces = []
        
        if persons:
            for person in persons:
                x1, y1, x2, y2 = person.bbox
                
                person_roi = frame[y1:y2, x1:x2]
                
                if person_roi.size > 0:
                    person_faces = self.face_detector.detect(person_roi)
                    
                    for pf in person_faces:
                        adjusted_bbox = (
                            pf.bbox[0] + x1,
                            pf.bbox[1] + y1,
                            pf.bbox[2] + x1,
                            pf.bbox[3] + y1
                        )
                        adjusted_face = FaceDetection(
                            bbox=adjusted_bbox,
                            confidence=pf.confidence,
                            is_frontal=pf.is_frontal,
                            landmarks=pf.landmarks
                        )
                        faces.append(adjusted_face)
                        
                        if pf.is_frontal:
                            frontal_faces.append(adjusted_face)
        
        has_persons = len(persons) > 0
        has_frontal = len(frontal_faces) > 0
        
        # Face recognition
        recognized_faces = []
        if has_frontal and self._known_embeddings:
            recognized_faces = self._recognize_faces(frame, frontal_faces)
        
        if has_persons:
            import time
            self.last_person_time = time.time()
        
        if has_persons and self.recording_service:
            self._handle_recording(frame, has_persons)
        
        if has_frontal and self.face_capture_service and has_persons:
            self._handle_face_capture(frame, frontal_faces)
        
        return PipelineResult(
            frame=frame,
            persons=persons,
            faces=faces,
            recognized_faces=recognized_faces,
            motion=motion_result,
            has_persons=has_persons,
            has_frontal_faces=has_frontal,
            recording_active=self.is_recording
        )

    def _handle_tracking(self, person: Detection) -> None:
        """Handle PTZ tracking."""
        if not self.ptz_controller or not self.ptz_controller.enabled:
            return
        
        target_pos = TargetPosition(
            x=person.bbox[0],
            y=person.bbox[1],
            width=person.bbox[2] - person.bbox[0],
            height=person.bbox[3] - person.bbox[1],
            center_x=person.center[0],
            center_y=person.center[1]
        )
        
        self.ptz_controller.track_target(target_pos)

    def _handle_recording(self, frame: np.ndarray, has_persons: bool) -> None:
        """Handle video recording."""
        import time
        
        if not self.is_recording and self.recording_service:
            h, w = frame.shape[:2]
            if self.recording_service.start_recording(self.camera_id, w, h):
                self.is_recording = True
        
        if self.is_recording and self.recording_service:
            self.recording_service.write_frame(self.camera_id, frame)
            
            if has_persons:
                self.recording_service.schedule_stop(self.camera_id, 10)

    def _handle_face_capture(self, frame: np.ndarray, faces: list[FaceDetection]) -> None:
        """Handle face capture."""
        if self.face_capture_service:
            self.face_capture_service.capture_faces(self.camera_id, frame, faces)

    def render_result(self, result: PipelineResult) -> np.ndarray:
        """Render detection results on frame."""
        return self.overlay_renderer.render_all(
            frame=result.frame,
            persons=result.persons,
            faces=result.faces,
            motion_regions=result.motion.motion_regions if result.motion else None
        )

    def stop_recording(self) -> None:
        """Stop current recording."""
        if self.is_recording and self.recording_service:
            self.recording_service.stop_recording(self.camera_id)
            self.is_recording = False

    def reset(self) -> None:
        """Reset pipeline state."""
        if self.tracker:
            self.tracker.reset()
        
        if self.motion_detector:
            self.motion_detector.reset()
        
        self.stop_recording()
