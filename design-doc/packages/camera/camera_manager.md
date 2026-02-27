# camera_manager.py Design Document

## Overview
Camera connection lifecycle management.

## Class: CameraConnection

Represents a connection to a single camera.

### Constructor
```python
CameraConnection(config: CameraConfig)
```

**Parameters:**
- `config` - Camera configuration

### Methods

| Method | Return | Description |
|--------|--------|-------------|
| `connect()` | `bool` | Connect to camera |
| `disconnect()` | `None` | Disconnect from camera |
| `is_active` (property) | `bool` | Check if connected |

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

### Usage

```python
from packages.camera.camera_manager import CameraManager

manager = CameraManager(max_cameras=4)
manager.add_camera(camera_config)
cameras = manager.get_all_cameras()
```
