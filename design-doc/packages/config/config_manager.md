# config_manager.py Design Document

## Overview
Configuration manager for loading and managing YAML configuration.

## Data Classes

### ONVIFConfig
- `enabled: bool` - Enable ONVIF
- `profile_s: bool` - Use ONVIF Profile S
- `ptz: bool` - Enable PTZ control
- `event_subscription: bool` - Subscribe to events

### PollingConfig
- `enabled: bool` - Enable polling mode
- `fps: int` - Frames per second
- `motion_threshold: int` - Motion threshold

### DetectionConfig
- `person_confidence: float` - YOLO confidence
- `face_confidence: float` - Face detection confidence
- `min_face_size: int` - Minimum face size

### RecordingConfig
- `enabled: bool` - Enable recording
- `pre_buffer: int` - Pre-event buffer (seconds)
- `post_buffer: int` - Post-event buffer (seconds)
- `output_dir: str` - Output directory

### FaceCaptureConfig
- `enabled: bool` - Enable face capture
- `output_dir: str` - Output directory
- `save_original: bool` - Save original frame

### CameraConfig
- `id: str` - Camera identifier
- `name: str` - Camera name
- `ip: str` - IP address
- `port: int` - Port
- `username: str` - Username
- `password: str` - Password
- `onvif: ONVIFConfig` - ONVIF config
- `polling: PollingConfig` - Polling config
- `detection: DetectionConfig` - Detection config
- `recording: RecordingConfig` - Recording config
- `face_capture: FaceCaptureConfig` - Face capture config

### SystemConfig
- `log_level: str` - Log level
- `log_file: str` - Log file path

### GlobalConfig
- `max_concurrent_cameras: int` - Max cameras
- `temp_dir: str` - Temp directory
- `cleanup_days: int` - Cleanup days

### AppConfig
- `system: SystemConfig` - System config
- `cameras: list[CameraConfig]` - Camera list
- `global_settings: GlobalConfig` - Global settings

## ConfigManager Class

### Constructor
```python
ConfigManager(config_path: Optional[str] = None)
```

### Methods

| Method | Return | Description |
|--------|--------|-------------|
| `load()` | `AppConfig` | Load configuration |
| `get_config()` | `AppConfig` | Get cached config |
| `reload()` | `AppConfig` | Reload configuration |
| `validate()` | `bool` | Validate configuration |
| `create_sample_config()` | `None` | Create sample config |

### Usage

```python
from packages.config.config_manager import ConfigManager

manager = ConfigManager("/path/to/config.yaml")
config = manager.get_config()

for camera in config.cameras:
    print(f"Camera: {camera.name}")
```
