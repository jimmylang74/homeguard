# MY|"""
# KM|Camera Manager - manages camera connections and lifecycle.
# HQ|"""

from typing import Optional

from loguru import logger

from packages.camera.onvif_client import ONVIFClient
from packages.camera.ptz_controller import PTZController
from packages.camera.usb_camera import USBCamera, USBCameraConfig
from packages.config.config_manager import CameraConfig, CameraType


class CameraConnection:
    """Represents a connection to a camera (IP or USB)."""
    
    def __init__(self, config: CameraConfig):
        self.config = config
        self._is_active = False
        
        # Create the appropriate camera based on type
        if config.camera_type == "usb":
            self._init_usb_camera(config)
        else:
            self._init_ip_camera(config)
    
    def _init_ip_camera(self, config: CameraConfig) -> None:
        """Initialize IP camera."""
        self.camera_type: CameraType = "ip"
        self.onvif_client = ONVIFClient(config)
        self.ptz_controller: Optional[PTZController] = None
        self.usb_camera: Optional[USBCamera] = None
    
    def _init_usb_camera(self, config: CameraConfig) -> None:
        """Initialize USB camera."""
        self.camera_type: CameraType = "usb"
        self.onvif_client = None
        self.ptz_controller = None
        
        # Convert CameraConfig to USBCameraConfig
        usb_config = USBCameraConfig(
            device_id=config.usb.device_id if config.usb else 0,
            width=config.usb.width if config.usb else 1280,
            height=config.usb.height if config.usb else 720,
            fps=config.usb.fps if config.usb else 30,
            auto_exposure=config.usb.auto_exposure if config.usb else True,
            brightness=config.usb.brightness if config.usb else 128,
            contrast=config.usb.contrast if config.usb else 128
        )
        self.usb_camera = USBCamera(usb_config)
    
    def connect(self) -> bool:
        """Connect to camera."""
        if self.camera_type == "usb":
            return self._connect_usb()
        else:
            return self._connect_ip()
    
    def _connect_ip(self) -> bool:
        """Connect to IP camera."""
        if self.onvif_client.connect():
            self.ptz_controller = PTZController(self.onvif_client)
            self._is_active = True
            logger.info(f"IP Camera connected: {self.config.id}")
            return True
        return False
    
    def _connect_usb(self) -> bool:
        """Connect to USB camera."""
        if self.usb_camera and self.usb_camera.connect():
            self._is_active = True
            logger.info(f"USB Camera connected: {self.config.id} (device {self.config.usb.device_id})")
            return True
        return False
    
    def disconnect(self) -> None:
        """Disconnect from camera."""
        if self.camera_type == "usb":
            if self.usb_camera:
                self.usb_camera.disconnect()
        else:
            if self.ptz_controller:
                self.ptz_controller.stop_tracking()
        
        self._is_active = False
        logger.info(f"Camera disconnected: {self.config.id}")
    
    def get_snapshot(self):
        """Get a snapshot from the camera."""
        if self.camera_type == "usb":
            if self.usb_camera:
                return self.usb_camera.get_snapshot()
        else:
            if self.onvif_client:
                return self.onvif_client.get_snapshot()
        return None
    
    @property
    def is_active(self) -> bool:
        return self._is_active
    
    @property
    def ptz_controller(self) -> Optional[PTZController]:
        """Get PTZ controller (only for IP cameras)."""
        return self._ptz_controller
    
    @ptz_controller.setter
    def ptz_controller(self, value: Optional[PTZController]) -> None:
        self._ptz_controller = value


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
