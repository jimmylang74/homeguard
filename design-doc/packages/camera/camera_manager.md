# camera_manager.py Design Document

## Overview
Camera connection lifecycle management for both IP and USB cameras.

## Class: CameraConnection

Represents a connection to a single camera (IP or USB).

### Constructor
```python
CameraConnection(config: CameraConfig)
```

**Parameters:**
- `config` - Camera configuration (supports camera_type: "ip" or "usb")

### Methods

| Method | Return | Description |
|--------|--------|-------------|
| `connect()` | `bool` | Connect to camera |
| `disconnect()` | `None` | Disconnect from camera |
| `get_snapshot()` | `np.ndarray` | Get current frame |
| `is_active` (property) | `bool` | Check if connected |

### Internal Implementation
- **IP Camera**: Uses ONVIFClient + PTZController
- **USB Camera**: Uses USBCamera with OpenCV VideoCapture

## Class: CameraManager

Manages multiple camera connections.

### Constructor
```python
CameraManager(max_cameras: int = 4)
```

**Parameters:**
- `max_cameras` - Maximum concurrent cameras

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `add_camera()` | `config: CameraConfig` | `bool` | Add and connect camera |
| `remove_camera()` | `camera_id: str` | `bool` | Remove and disconnect |
| `get_camera()` | `camera_id: str` | `CameraConnection` | Get camera |
| `get_all_cameras()` | - | `dict` | Get all cameras |
| `disconnect_all()` | - | `None` | Disconnect all |

## Usage

### IP Camera
```python
from packages.config.config_manager import CameraConfig

config = CameraConfig(
    id="cam_001",
    name="Front Door",
    camera_type="ip",
    ip="192.168.1.100",
    port=8080,
    username="admin",
    password="admin123"
)

manager = CameraManager()
manager.add_camera(config)
```

### USB Camera
```python
from packages.config.config_manager import CameraConfig, USBCameraConfig

config = CameraConfig(
    id="cam_002",
    name="Living Room",
    camera_type="usb",
    usb=USBCameraConfig(
        device_id=0,
        width=1280,
        height=720,
        fps=30
    )
)

manager = CameraManager()
manager.add_camera(config)
```

## Camera Type Selection

The camera type is determined by `camera_type` field in CameraConfig:

- `"ip"` - IP Camera (ONVIF)
- `"usb"` - USB Camera (OpenCV)
