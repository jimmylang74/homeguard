"""
PTZ Controller for camera pan/tilt/zoom control.
Handles target tracking and camera movement.
"""

from dataclasses import dataclass

import numpy as np
from loguru import logger

from packages.camera.onvif_client import ONVIFClient


@dataclass
class PTZPosition:
    """PTZ position in normalized coordinates."""
    pan: float
    tilt: float
    zoom: float


@dataclass
class TargetPosition:
    """Target position in frame coordinates."""
    x: int
    y: int
    width: int
    height: int
    center_x: float
    center_y: float


class PTZController:
    """PTZ camera controller for target tracking."""

    def __init__(self, onvif_client: ONVIFClient, frame_width: int = 1920, frame_height: int = 1080):
        self.onvif_client = onvif_client
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.enabled = onvif_client.config.onvif.ptz
        
        self.center_threshold = 0.1
        self.max_speed = 1.0
        self.min_speed = 0.1
        
        self.last_move_time = 0
        self.move_interval = 0.5

    def update_frame_size(self, width: int, height: int) -> None:
        """Update frame dimensions."""
        self.frame_width = width
        self.frame_height = height

    def calculate_ptz_move(self, target: TargetPosition) -> tuple[float, float, float]:
        """Calculate PTZ movement based on target position.
        
        Args:
            target: Target position in frame
            
        Returns:
            Tuple of (pan_speed, tilt_speed, zoom_speed)
        """
        if not self.enabled:
            return 0.0, 0.0, 0.0
        
        frame_center_x = self.frame_width / 2
        frame_center_y = self.frame_height / 2
        
        target_center_x = target.x + target.width / 2
        target_center_y = target.y + target.height / 2
        
        dx = (target_center_x - frame_center_x) / frame_center_x
        dy = (target_center_y - frame_center_y) / frame_center_y
        
        abs_dx = abs(dx)
        abs_dy = abs(dy)
        
        pan_speed = 0.0
        tilt_speed = 0.0
        
        if abs_dx > self.center_threshold:
            pan_speed = self._calculate_speed(abs_dx)
            pan_speed = pan_speed if dx > 0 else -pan_speed
        
        if abs_dy > self.center_threshold:
            tilt_speed = self._calculate_speed(abs_dy)
            tilt_speed = tilt_speed if dy > 0 else -tilt_speed
        
        zoom_speed = self._calculate_zoom_speed(target.width, target.height)
        
        return pan_speed, tilt_speed, zoom_speed

    def _calculate_speed(self, distance: float) -> float:
        """Calculate movement speed based on distance from center."""
        speed = self.min_speed + (self.max_speed - self.min_speed) * min(distance, 1.0)
        return speed

    def _calculate_zoom_speed(self, target_width: int, target_height: int) -> float:
        """Calculate zoom speed based on target size."""
        target_area = target_width * target_height
        frame_area = self.frame_width * self.frame_height
        
        ratio = target_area / frame_area
        
        if ratio < 0.05:
            return 0.5
        elif ratio > 0.3:
            return -0.5
        return 0.0

    def track_target(self, target: TargetPosition) -> bool:
        """Track target by moving PTZ.
        
        Args:
            target: Target to track
            
        Returns:
            True if PTZ command sent successfully
        """
        if not self.enabled:
            return False
        
        import time
        current_time = time.time()
        if current_time - self.last_move_time < self.move_interval:
            return False
        
        pan, tilt, zoom = self.calculate_ptz_move(target)
        
        if abs(pan) < 0.05 and abs(tilt) < 0.05:
            return False
        
        success = self.onvif_client.continuous_move(pan, tilt, zoom)
        
        if success:
            self.last_move_time = current_time
            logger.debug(f"PTZ move: pan={pan:.2f}, tilt={tilt:.2f}, zoom={zoom:.2f}")
        
        return success

    def center_on_target(self, target: TargetPosition) -> bool:
        """Move camera to center on target."""
        if not self.enabled:
            return False
        
        pan, tilt, zoom = self.calculate_ptz_move(target)
        
        if abs(pan) < 0.05 and abs(tilt) < 0.05:
            return True
        
        return self.onvif_client.continuous_move(pan, tilt, zoom)

    def stop_tracking(self) -> bool:
        """Stop PTZ movement."""
        if not self.enabled:
            return False
        
        return self.onvif_client.stop_ptz()

    def set_threshold(self, threshold: float) -> None:
        """Set center threshold for tracking."""
        self.center_threshold = max(0.01, min(0.5, threshold))

    def set_speed_range(self, min_speed: float, max_speed: float) -> None:
        """Set PTZ speed range."""
        self.min_speed = max(0.0, min(1.0, min_speed))
        self.max_speed = max(0.0, min(1.0, max_speed))
