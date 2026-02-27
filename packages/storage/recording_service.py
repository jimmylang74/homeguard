"""
Recording Service - handles video recording to local storage.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
from loguru import logger


class VideoRecorder:
    """Video recorder for saving footage."""

    def __init__(
        self,
        output_dir: str,
        camera_id: str,
        fps: int = 25,
        codec: str = "mp4v",
        pre_buffer_frames: int = 0
    ):
        self.output_dir = Path(output_dir)
        self.camera_id = camera_id
        self.fps = fps
        self.codec = codec
        self.pre_buffer_frames = pre_buffer_frames
        
        self.writer: Optional[cv2.VideoWriter] = None
        self.output_path: Optional[Path] = None
        self.is_recording = False
        self.frame_count = 0
        
        self.pre_buffer: list[np.ndarray] = []
        self.max_buffer_size = pre_buffer_frames

    def start(self, frame_width: int, frame_height: int) -> bool:
        """Start recording."""
        if self.is_recording:
            return True
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_path = self.output_dir / f"{self.camera_id}_{timestamp}.mp4"
        
        fourcc = cv2.VideoWriter_fourcc(*self.codec)
        
        self.writer = cv2.VideoWriter(
            str(self.output_path),
            fourcc,
            self.fps,
            (frame_width, frame_height)
        )
        
        if not self.writer.isOpened():
            logger.error(f"Failed to start recording: {self.output_path}")
            return False
        
        self.is_recording = True
        self.frame_count = 0
        
        for frame in self.pre_buffer:
            self.writer.write(frame)
            self.frame_count += 1
        
        self.pre_buffer.clear()
        
        logger.info(f"Started recording: {self.output_path}")
        return True

    def write_frame(self, frame: np.ndarray) -> None:
        """Write frame to recording."""
        if not self.is_recording:
            if self.max_buffer_size > 0:
                self._buffer_frame(frame)
            return
        
        self.writer.write(frame)
        self.frame_count += 1

    def _buffer_frame(self, frame: np.ndarray) -> None:
        """Buffer frame for pre-recording."""
        self.pre_buffer.append(frame.copy())
        
        if len(self.pre_buffer) > self.max_buffer_size:
            self.pre_buffer.pop(0)

    def stop(self) -> Optional[str]:
        """Stop recording and return output path."""
        if not self.is_recording:
            return None
        
        self.is_recording = False
        
        if self.writer:
            self.writer.release()
            self.writer = None
        
        output_path = str(self.output_path) if self.output_path else None
        
        logger.info(f"Stopped recording: {output_path}, frames: {self.frame_count}")
        
        return output_path

    def __del__(self):
        """Cleanup on deletion."""
        if self.is_recording:
            self.stop()


class RecordingService:
    """Service for managing video recordings."""

    def __init__(
        self,
        output_dir: str,
        pre_buffer_seconds: int = 5,
        post_buffer_seconds: int = 10,
        fps: int = 25
    ):
        self.output_dir = output_dir
        self.pre_buffer_seconds = pre_buffer_seconds
        self.post_buffer_seconds = post_buffer_seconds
        self.fps = fps
        
        self.active_recorders: dict[str, VideoRecorder] = {}
        self.recording_end_times: dict[str, float] = {}

    def create_recorder(self, camera_id: str) -> VideoRecorder:
        """Create a new recorder for a camera."""
        pre_buffer_frames = self.pre_buffer_seconds * self.fps
        
        recorder = VideoRecorder(
            output_dir=self.output_dir,
            camera_id=camera_id,
            fps=self.fps,
            pre_buffer_frames=pre_buffer_frames
        )
        
        return recorder

    def start_recording(
        self,
        camera_id: str,
        frame_width: int,
        frame_height: int
    ) -> bool:
        """Start recording for a camera."""
        if camera_id in self.active_recorders:
            logger.warning(f"Already recording: {camera_id}")
            return True
        
        recorder = self.create_recorder(camera_id)
        
        if recorder.start(frame_width, frame_height):
            self.active_recorders[camera_id] = recorder
            return True
        
        return False

    def write_frame(self, camera_id: str, frame: np.ndarray) -> None:
        """Write frame to camera's recording."""
        if camera_id in self.active_recorders:
            self.active_recorders[camera_id].write_frame(frame)

    def stop_recording(self, camera_id: str) -> Optional[str]:
        """Stop recording for a camera."""
        if camera_id not in self.active_recorders:
            return None
        
        recorder = self.active_recorders[camera_id]
        output_path = recorder.stop()
        
        del self.active_recorders[camera_id]
        
        if camera_id in self.recording_end_times:
            del self.recording_end_times[camera_id]
        
        return output_path

    def schedule_stop(self, camera_id: str, delay_seconds: int) -> None:
        """Schedule recording to stop after delay."""
        import time
        self.recording_end_times[camera_id] = time.time() + delay_seconds

    def check_scheduled_stops(self) -> list[str]:
        """Check and stop recordings that have reached their scheduled time."""
        import time
        to_stop = []
        
        for camera_id, end_time in self.recording_end_times.items():
            if time.time() >= end_time:
                to_stop.append(camera_id)
        
        for camera_id in to_stop:
            self.stop_recording(camera_id)
        
        return to_stop

    def stop_all(self) -> list[str]:
        """Stop all active recordings."""
        stopped = list(self.active_recorders.keys())
        
        for camera_id in stopped:
            self.stop_recording(camera_id)
        
        return stopped

    def get_active_recordings(self) -> list[str]:
        """Get list of cameras with active recordings."""
        return list(self.active_recorders.keys())
