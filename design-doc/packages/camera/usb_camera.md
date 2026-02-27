# usb_camera.py Design Document

## Overview
USB camera handler using OpenCV VideoCapture.

## Class: USBCameraConfig

Configuration for USB camera.

### Fields
- `device_id: int` - Video device ID (default: 0, /dev/video0)
- `width: int` - Frame width (default: 1280)
- `height: int` - Frame height (default: 720)
- `fps: int` - Frames per second (default: 30)
- `auto_exposure: bool` - Auto exposure (default: True)
- `brightness: int` - Brightness (default: 128)
- `contrast: int` - Contrast (default: 128)

## Class: USBCamera

USB camera handler.

### Constructor
```python
USBCamera(config: USBCameraConfig)
```

### Methods

| Method | Return | Description |
|--------|--------|-------------|
| `connect()` | `bool` | Connect to USB camera |
| `disconnect()` | `None` | Disconnect from camera |
| `is_connected()` | `bool` | Check connection status |
| `get_snapshot()` | `np.ndarray` | Get current frame |
| `get_stream_url()` | `str` | Get device path |

### Properties
- `frame_width` - Frame width
- `frame_height` - Frame height
- `fps` - Frames per second
- `is_active` - Active status

## Usage

```python
from packages.camera.usb_camera import USBCamera, USBCameraConfig

config = USBCameraConfig(
    device_id=0,
    width=1280,
    height=720,
    fps=30
)

camera = USBCamera(config)
camera.connect()

frame = camera.get_snapshot()
camera.disconnect()
```

## USBCameraManager

Manages multiple USB cameras.

### Methods

| Method | Return | Description |
|--------|--------|-------------|
| `add_camera()` | `bool` | Add USB camera |
| `remove_camera()` | `bool` | Remove camera |
| `get_camera()` | `USBCamera` | Get camera by device ID |
| `list_cameras()` | `list[int]` | List available cameras |
| `disconnect_all()` | `None` | Disconnect all cameras |

## Implementation Details

1. Uses OpenCV VideoCapture (cv2)
2. Supports V4L2 backend on Linux
3. Configurable resolution and FPS
4. Manual or auto exposure control

## Device Detection

```python
# List available USB cameras
manager = USBCameraManager()
cameras = manager.list_cameras()
# Returns: [0, 1, 2] for /dev/video0, /dev/video1, etc.
```
