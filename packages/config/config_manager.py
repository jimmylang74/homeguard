"""
HomeGuard Configuration Manager
Loads and manages application configuration from YAML files.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Literal

import yaml
from loguru import logger


CameraType = Literal["ip", "usb"]


@dataclass
class USBCameraConfig:
    """USB camera configuration."""
    device_id: int = 0
    width: int = 1280
    height: int = 720
    fps: int = 30
    auto_exposure: bool = True
    brightness: int = 128
    contrast: int = 128

@dataclass
class ONVIFConfig:
    """ONVIF protocol configuration for a camera."""
    enabled: bool = True
    profile_s: bool = True
    ptz: bool = False
    event_subscription: bool = True


@dataclass
class PollingConfig:
    """Polling mode configuration (used when Profile S is not supported)."""
    enabled: bool = False
    fps: int = 5
    motion_threshold: int = 30


@dataclass
class DetectionConfig:
    """Object detection configuration."""
    person_confidence: float = 0.5
    face_confidence: float = 0.7
    min_face_size: int = 80


@dataclass
class RecordingConfig:
    """Video recording configuration."""
    enabled: bool = True
    pre_buffer: int = 5
    post_buffer: int = 10
    output_dir: str = "/var/lib/homeguard/recordings"


@dataclass
class FaceCaptureConfig:
    """Face capture configuration."""
    enabled: bool = True
    output_dir: str = "/var/lib/homeguard/faces"
    save_original: bool = True


@dataclass
class CameraConfig:
    """Individual camera configuration."""
    id: str
    name: str
    camera_type: CameraType = "ip"  # "ip" or "usb"
    
    # IP Camera settings
    ip: str = "192.168.1.1"
    port: int = 8080
    username: str = "admin"
    password: str = "admin"
    
    # USB Camera settings
    usb: Optional[USBCameraConfig] = field(default_factory=USBCameraConfig)
    
    # Common settings
    onvif: ONVIFConfig = field(default_factory=ONVIFConfig)
    polling: PollingConfig = field(default_factory=PollingConfig)
    detection: DetectionConfig = field(default_factory=DetectionConfig)
    recording: RecordingConfig = field(default_factory=RecordingConfig)
    face_capture: FaceCaptureConfig = field(default_factory=FaceCaptureConfig)


@dataclass
class SystemConfig:
    """System-wide configuration."""
    log_level: str = "INFO"
    log_file: str = "/var/log/homeguard/homeguard.log"


@dataclass
class GlobalConfig:
    """Global configuration settings."""
    max_concurrent_cameras: int = 4
    temp_dir: str = "/tmp/homeguard"
    cleanup_days: int = 30


@dataclass
class AppConfig:
    """Main application configuration."""
    system: SystemConfig = field(default_factory=SystemConfig)
    cameras: list[CameraConfig] = field(default_factory=list)
    global_settings: GlobalConfig = field(default_factory=GlobalConfig)


class ConfigManager:
    """Manages application configuration loading and validation."""

    DEFAULT_CONFIG = {
        "system": {
            "log_level": "INFO",
            "log_file": "/var/log/homeguard/homeguard.log"
        },
        "global": {
            "max_concurrent_cameras": 4,
            "temp_dir": "/tmp/homeguard",
            "cleanup_days": 30
        },
        "cameras": []
    }

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or os.environ.get(
            "HOMEGUARD_CONFIG", 
            "/workspace/homeguard/config.yaml"
        )
        self._config: Optional[AppConfig] = None

    def load(self) -> AppConfig:
        """Load configuration from YAML file."""
        logger.info(f"Loading configuration from: {self.config_path}")

        if not os.path.exists(self.config_path):
            logger.warning(f"Config file not found: {self.config_path}, using defaults")
            return self._create_default_config()

        try:
            with open(self.config_path, 'r') as f:
                raw_config = yaml.safe_load(f)

            return self._parse_config(raw_config)
        except yaml.YAMLError as e:
            logger.error(f"Failed to parse config file: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            raise

    def _parse_config(self, raw_config: dict) -> AppConfig:
        """Parse raw configuration dictionary into typed config objects."""
        system_data = raw_config.get("system", {})
        system = SystemConfig(
            log_level=system_data.get("log_level", "INFO"),
            log_file=system_data.get("log_file", "/var/log/homeguard/homeguard.log")
        )

        global_data = raw_config.get("global", {})
        global_settings = GlobalConfig(
            max_concurrent_cameras=global_data.get("max_concurrent_cameras", 4),
            temp_dir=global_data.get("temp_dir", "/tmp/homeguard"),
            cleanup_days=global_data.get("cleanup_days", 30)
        )

        cameras = []
        for cam_data in raw_config.get("cameras", []):
            onvif_data = cam_data.get("onvif", {})
            onvif = ONVIFConfig(
                enabled=onvif_data.get("enabled", True),
                profile_s=onvif_data.get("profile_s", True),
                ptz=onvif_data.get("ptz", False),
                event_subscription=onvif_data.get("event_subscription", True)
            )

            polling_data = cam_data.get("polling", {})
            polling = PollingConfig(
                enabled=polling_data.get("enabled", False),
                fps=polling_data.get("fps", 5),
                motion_threshold=polling_data.get("motion_threshold", 30)
            )

            detection_data = cam_data.get("detection", {})
            detection = DetectionConfig(
                person_confidence=detection_data.get("person_confidence", 0.5),
                face_confidence=detection_data.get("face_confidence", 0.7),
                min_face_size=detection_data.get("min_face_size", 80)
            )

            recording_data = cam_data.get("recording", {})
            recording = RecordingConfig(
                enabled=recording_data.get("enabled", True),
                pre_buffer=recording_data.get("pre_buffer", 5),
                post_buffer=recording_data.get("post_buffer", 10),
                output_dir=recording_data.get("output_dir", "/var/lib/homeguard/recordings")
            )

            face_capture = FaceCaptureConfig(
                enabled=face_capture_data.get("enabled", True),
                output_dir=face_capture_data.get("output_dir", "/var/lib/homeguard/faces"),
                save_original=face_capture_data.get("save_original", True)
            )
            
            # Parse USB camera config
            usb_data = cam_data.get("usb", {})
            usb = USBCameraConfig(
                device_id=usb_data.get("device_id", 0),
                width=usb_data.get("width", 1280),
                height=usb_data.get("height", 720),
                fps=usb_data.get("fps", 30),
                auto_exposure=usb_data.get("auto_exposure", True),
                brightness=usb_data.get("brightness", 128),
                contrast=usb_data.get("contrast", 128)
            )
            
            camera = CameraConfig(
                id=cam_data.get("id", ""),
                name=cam_data.get("name", ""),
                camera_type=cam_data.get("camera_type", "ip"),
                ip=cam_data.get("ip", "192.168.1.1"),
                port=cam_data.get("port", 8080),
                username=cam_data.get("username", "admin"),
                password=cam_data.get("password", "admin"),
                usb=usb,
                onvif=onvif,
                polling=polling,
                detection=detection,
                recording=recording,
                face_capture=face_capture
            )

            camera = CameraConfig(
                id=cam_data.get("id", ""),
                name=cam_data.get("name", ""),
                ip=cam_data.get("ip", ""),
                port=cam_data.get("port", 8080),
                username=cam_data.get("username", "admin"),
                password=cam_data.get("password", "admin"),
                onvif=onvif,
                polling=polling,
                detection=detection,
                recording=recording,
                face_capture=face_capture
            )
            cameras.append(camera)

        return AppConfig(
            system=system,
            cameras=cameras,
            global_settings=global_settings
        )

    def _create_default_config(self) -> AppConfig:
        """Create default configuration."""
        return AppConfig(
            system=SystemConfig(),
            cameras=[],
            global_settings=GlobalConfig()
        )

    def get_config(self) -> AppConfig:
        """Get loaded configuration, loading if necessary."""
        if self._config is None:
            self._config = self.load()
        return self._config

    def reload(self) -> AppConfig:
        """Reload configuration from file."""
        self._config = self.load()
        return self._config

    @staticmethod
    def create_sample_config(output_path: str) -> None:
        """Create a sample configuration file."""
        sample_config = {
            "system": {
                "log_level": "INFO",
                "log_file": "/var/log/homeguard/homeguard.log"
            },
            "global": {
                "max_concurrent_cameras": 4,
                "temp_dir": "/tmp/homeguard",
                "cleanup_days": 30
            },
            "cameras": [
                {
                    "id": "camera_001",
                    "name": "Front Door",
                    "ip": "192.168.1.100",
                    "port": 8080,
                    "username": "admin",
                    "password": "admin123",
                    "onvif": {
                        "enabled": True,
                        "profile_s": True,
                        "ptz": True,
                        "event_subscription": True
                    },
                    "polling": {
                        "enabled": False,
                        "fps": 5,
                        "motion_threshold": 30
                    },
                    "detection": {
                        "person_confidence": 0.5,
                        "face_confidence": 0.7,
                        "min_face_size": 80
                    },
                    "recording": {
                        "enabled": True,
                        "pre_buffer": 5,
                        "post_buffer": 10,
                        "output_dir": "/var/lib/homeguard/recordings"
                    },
                    "face_capture": {
                        "enabled": True,
                        "output_dir": "/var/lib/homeguard/faces",
                        "save_original": True
                    }
                }
            ]
        }

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w') as f:
            yaml.dump(sample_config, f, default_flow_style=False)

        logger.info(f"Sample config created at: {output_path}")


def get_config_manager(config_path: Optional[str] = None) -> ConfigManager:
    """Get singleton config manager instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager(config_path)
    return _config_manager


_config_manager: Optional[ConfigManager] = None
