"""
Camera Manager - manages camera connections and lifecycle.
"""

from typing import Optional

from loguru import logger

from packages.camera.onvif_client import ONVIFClient
from packages.camera.ptz_controller import PTZController
from packages.config.config_manager import CameraConfig


class CameraConnection:
    """Represents a connection to a camera."""

    def __init__(self, config: CameraConfig):
        self.config = config
        self.onvif_client = ONVIFClient(config)
        self.ptz_controller: Optional[PTZController] = None
        self._is_active = False

    def connect(self) -> bool:
        """Connect to camera."""
        if self.onvif_client.connect():
            self.ptz_controller = PTZController(self.onvif_client)
            self._is_active = True
            logger.info(f"Camera connected: {self.config.id}")
            return True
        return False

    def disconnect(self) -> None:
        """Disconnect from camera."""
        if self.ptz_controller:
            self.ptz_controller.stop_tracking()
        self._is_active = False
        logger.info(f"Camera disconnected: {self.config.id}")

    @property
    def is_active(self) -> bool:
        return self._is_active


class CameraManager:
    """Manages multiple camera connections."""

    def __init__(self, max_cameras: int = 4):
        self.max_cameras = max_cameras
        self.cameras: dict[str, CameraConnection] = {}

    def add_camera(self, config: CameraConfig) -> bool:
        """Add and connect a camera."""
        if len(self.cameras) >= self.max_cameras:
            logger.error(f"Maximum camera limit reached: {self.max_cameras}")
            return False

        if config.id in self.cameras:
            logger.warning(f"Camera already exists: {config.id}")
            return True

        connection = CameraConnection(config)
        if connection.connect():
            self.cameras[config.id] = connection
            return True
        
        return False

    def remove_camera(self, camera_id: str) -> bool:
        """Remove a camera."""
        if camera_id in self.cameras:
            self.cameras[camera_id].disconnect()
            del self.cameras[camera_id]
            return True
        return False

    def get_camera(self, camera_id: str) -> Optional[CameraConnection]:
        """Get camera connection."""
        return self.cameras.get(camera_id)

    def get_all_cameras(self) -> dict[str, CameraConnection]:
        """Get all camera connections."""
        return self.cameras

    def disconnect_all(self) -> None:
        """Disconnect all cameras."""
        for connection in self.cameras.values():
            connection.disconnect()
        self.cameras.clear()

    @property
    def camera_count(self) -> int:
        return len(self.cameras)
