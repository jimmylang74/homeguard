"""
Main Monitor - orchestrates the entire monitoring system.
"""

import signal
import sys
import threading
import time
from typing import Optional

from loguru import logger

from packages.camera.camera_manager import CameraManager, CameraConnection
from packages.config.config_manager import AppConfig, CameraConfig
from packages.core.pipeline import DetectionPipeline
from packages.detection.face_detector import FaceDetector
from packages.detection.motion_detector import MotionDetector
from packages.detection.yolo_detector import YOLODetector
from packages.event.event_monitor import EventMonitor
from packages.process.overlay_renderer import OverlayRenderer
from packages.process.video_stream import VideoStream
from packages.storage.face_capture_service import FaceCaptureService
from packages.storage.recording_service import RecordingService


class CameraMonitor:
    """Monitors a single camera."""

    def __init__(self, config: CameraConfig):
        self.config = config
        
        self.camera_connection: Optional[CameraConnection] = None
        self.video_stream: Optional[VideoStream] = None
        self.event_monitor: Optional[EventMonitor] = None
        self.pipeline: Optional[DetectionPipeline] = None
        
        self.is_running = False
        self.process_thread: Optional[threading.Thread] = None

    def initialize(self) -> bool:
        """Initialize camera monitoring."""
        logger.info(f"Initializing camera monitor: {self.config.id}")
        
        self.camera_connection = CameraConnection(self.config)
        
        if not self.camera_connection.connect():
            logger.error(f"Failed to connect camera: {self.config.id}")
            return False
        
        yolo_detector = YOLODetector(confidence=self.config.detection.person_confidence)
        yolo_detector.initialize()
        
        face_detector = FaceDetector(
            confidence=self.config.detection.face_confidence,
            min_face_size=self.config.detection.min_face_size
        )
        face_detector.initialize()
        
        motion_detector = None
        if not self.config.onvif.profile_s:
            motion_detector = MotionDetector(
                threshold=self.config.polling.motion_threshold
            )
        
        recording_service = None
        if self.config.recording.enabled:
            recording_service = RecordingService(
                output_dir=self.config.recording.output_dir,
                pre_buffer_seconds=self.config.recording.pre_buffer,
                post_buffer_seconds=self.config.recording.post_buffer
            )
        
        face_capture_service = None
        if self.config.face_capture.enabled:
            face_capture_service = FaceCaptureService(
                output_dir=self.config.face_capture.output_dir,
                save_original=self.config.face_capture.save_original
            )
        
        self.pipeline = DetectionPipeline(
            camera_id=self.config.id,
            yolo_detector=yolo_detector,
            face_detector=face_detector,
            motion_detector=motion_detector,
            ptz_controller=self.camera_connection.ptz_controller,
            recording_service=recording_service,
            face_capture_service=face_capture_service,
            track_enabled=self.config.onif.ptz
        )
        
        self.video_stream = VideoStream(
            onvif_client=self.camera_connection.onvif_client,
            fps=self.config.polling.fps if not self.config.onvif.profile_s else 5
        )
        
        self.video_stream.set_callback(self._on_frame)
        
        if self.config.onvif.profile_s and self.config.onvif.event_subscription:
            self.event_monitor = EventMonitor(
                onvif_client=self.camera_connection.onvif_client
            )
            self.event_monitor.set_callback(self._on_event)
            self.event_monitor.start()
        
        logger.info(f"Camera monitor initialized: {self.config.id}")
        return True

    def start(self) -> bool:
        """Start monitoring."""
        if self.is_running:
            return True
        
        if not self.pipeline:
            if not self.initialize():
                return False
        
        self.is_running = True
        
        if self.video_stream:
            self.video_stream.start()
        
        self.process_thread = threading.Thread(target=self._process_loop, daemon=True)
        self.process_thread.start()
        
        logger.info(f"Camera monitoring started: {self.config.id}")
        return True

    def stop(self) -> None:
        """Stop monitoring."""
        self.is_running = False
        
        if self.video_stream:
            self.video_stream.stop()
        
        if self.event_monitor:
            self.event_monitor.stop()
        
        if self.pipeline:
            self.pipeline.stop_recording()
        
        if self.camera_connection:
            self.camera_connection.disconnect()
        
        logger.info(f"Camera monitoring stopped: {self.config.id}")

    def _on_frame(self, frame) -> None:
        """Handle incoming frame."""
        if not self.is_running:
            return
        
        if self.pipeline:
            result = self.pipeline.process_frame(frame)
            
            if result.has_persons:
                logger.debug(f"Person detected on camera {self.config.id}")

    def _on_event(self, event) -> None:
        """Handle motion event."""
        logger.info(f"Motion event on camera {self.config.id}: {event.source}")
        
        frame = self.camera_connection.onvif_client.get_snapshot()
        
        if frame is not None and self.pipeline:
            self.pipeline.process_frame(frame)

    def _process_loop(self) -> None:
        """Main processing loop for non-ONVIF mode."""
        while self.is_running:
            if self.config.onvif.profile_s:
                time.sleep(0.1)
            else:
                time.sleep(1.0 / self.config.polling.fps)


class HomeGuardMonitor:
    """Main monitoring system orchestrator."""

    def __init__(self, config: AppConfig):
        self.config = config
        self.camera_monitors: dict[str, CameraMonitor] = {}
        self.is_running = False
        
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame) -> None:
        """Handle shutdown signals."""
        logger.info("Received shutdown signal")
        self.stop()
        sys.exit(0)

    def start(self) -> bool:
        """Start the monitoring system."""
        logger.info("Starting HomeGuard monitoring system")
        
        for camera_config in self.config.cameras:
            monitor = CameraMonitor(camera_config)
            
            if monitor.start():
                self.camera_monitors[camera_config.id] = monitor
            else:
                logger.error(f"Failed to start monitor for camera: {camera_config.id}")
        
        if not self.camera_monitors:
            logger.error("No cameras started successfully")
            return False
        
        self.is_running = True
        
        logger.info(f"HomeGuard started with {len(self.camera_monitors)} cameras")
        return True

    def stop(self) -> None:
        """Stop the monitoring system."""
        logger.info("Stopping HomeGuard monitoring system")
        
        for monitor in self.camera_monitors.values():
            monitor.stop()
        
        self.camera_monitors.clear()
        
        self.is_running = False
        
        logger.info("HomeGuard stopped")

    def get_status(self) -> dict:
        """Get system status."""
        return {
            "running": self.is_running,
            "cameras": len(self.camera_monitors),
            "camera_details": {
                cam_id: {
                    "name": mon.config.name,
                    "ip": mon.config.ip
                }
                for cam_id, mon in self.camera_monitors.items()
            }
        }
