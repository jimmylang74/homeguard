# MY|"""
# USB Camera - manages USB camera connections and frame capture.
# HQ|"""

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
from loguru import logger


@dataclass
class USBCameraConfig:
    """Configuration for USB camera."""
    device_id: int = 0  # /dev/video0
    width: int = 1280  # Frame width
    height: int = 720  # Frame height
    fps: int = 30  # Frames per second
    auto_exposure: bool = True
    brightness: int = 128
    contrast: int = 128


class USBCamera:
    """USB camera handler using OpenCV VideoCapture."""
    
    def __init__(self, config: USBCameraConfig):
        self.config = config
        self._capture: Optional[cv2.VideoCapture] = None
        self._is_active = False
        self._frame_width = config.width
        self._frame_height = config.height
        
    def connect(self) -> bool:
        """Connect to USB camera."""
        try:
            logger.info(f"Connecting to USB camera: device {self.config.device_id}")
            
            # Open video capture device
            self._capture = cv2.VideoCapture(self.config.device_id, cv2.CAP_V4L2)
            
            if not self._capture.isOpened():
                # Try without V4L2 backend
                self._capture = cv2.VideoCapture(self.config.device_id)
                
            if not self._capture.isOpened():
                logger.error(f"Failed to open USB camera: device {self.config.device_id}")
                return False
            
            # Set camera properties
            self._set_camera_properties()
            
            # Verify resolution
            actual_width = int(self._capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self._capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            logger.info(f"USB camera connected: {actual_width}x{actual_height} @ {self.config.fps}fps")
            self._is_active = True
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to USB camera: {e}")
            return False
    
    def _set_camera_properties(self) -> None:
        """Set camera properties."""
        if self._capture is None:
            return
            
        # Set resolution
        self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.width)
        self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.height)
        
        # Set FPS
        self._capture.set(cv2.CAP_PROP_FPS, self.config.fps)
        
        # Set brightness (if not auto)
        if not self.config.auto_exposure:
            self._capture.set(cv2.CAP_PROP_BRIGHTNESS, self.config.brightness)
            self._capture.set(cv2.CAP_PROP_CONTRAST, self.config.contrast)
        
        # Set auto exposure
        if self.config.auto_exposure:
            self._capture.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)  # 0.25 = auto
        else:
            self._capture.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.75)  # 0.75 = manual
    
    def disconnect(self) -> None:
        """Disconnect from USB camera."""
        if self._capture is not None:
            self._capture.release()
            self._capture = None
        
        self._is_active = False
        logger.info(f"USB camera disconnected: device {self.config.device_id}")
    
    def is_connected(self) -> bool:
        """Check if camera is connected."""
        if self._capture is None:
            return False
        
        # Verify camera is still open
        return self._capture.isOpened() and self._is_active
    
    def get_snapshot(self) -> Optional[np.ndarray]:
        """Get a single frame from the camera."""
        if not self.is_connected():
            logger.warning("USB camera not connected")
            return None
        
        try:
            ret, frame = self._capture.read()
            if ret and frame is not None:
                return frame
            else:
                logger.warning("Failed to read frame from USB camera")
                return None
                
        except Exception as e:
            logger.error(f"Error reading frame from USB camera: {e}")
            return None
    
    def get_stream_url(self) -> str:
        """Get stream URL (for compatibility)."""
        # USB cameras don't have a stream URL
        return f"/dev/video{self.config.device_id}"
    
    @property
    def frame_width(self) -> int:
        """Get frame width."""
        return self._frame_width
    
    @property
    def frame_height(self) -> int:
        """Get frame height."""
        return self._frame_height
    
    @property
    def fps(self) -> int:
        """Get FPS."""
        return self.config.fps
    
    @property
    def is_active(self) -> bool:
        """Check if camera is active."""
        return self._is_active


class USBCameraManager:
    """Manages USB camera connections."""
    
    def __init__(self):
        self._cameras: dict[int, USBCamera] = {}
    
    def add_camera(self, config: USBCameraConfig) -> bool:
        """Add and connect a USB camera."""
        if config.device_id in self._cameras:
            logger.warning(f"USB camera already exists: device {config.device_id}")
            return True
        
        camera = USBCamera(config)
        if camera.connect():
            self._cameras[config.device_id] = camera
            return True
        
        return False
    
    def remove_camera(self, device_id: int) -> bool:
        """Remove a USB camera."""
        if device_id in self._cameras:
            self._cameras[device_id].disconnect()
            del self._cameras[device_id]
            return True
        return False
    
    def get_camera(self, device_id: int) -> Optional[USBCamera]:
        """Get USB camera by device ID."""
        return self._cameras.get(device_id)
    
    def list_cameras(self) -> list[int]:
        """List available USB cameras."""
        available = []
        for i in range(10):  # Check first 10 devices
            try:
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    available.append(i)
                    cap.release()
            except:
                continue
        return available
    
    def disconnect_all(self) -> None:
        """Disconnect all USB cameras."""
        for camera in self._cameras.values():
            camera.disconnect()
        self._cameras.clear()
