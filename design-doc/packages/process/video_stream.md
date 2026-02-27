# video_stream.py Design Document

## Overview
Video stream handler for camera frame capture.

## Class: VideoStream

Video stream handler for camera frames.

### Constructor
```python
VideoStream(onvif_client: ONVIFClient, fps: int = 5)
```

**Parameters:**
- `onvif_client` - ONVIF client instance
- `fps` - Target frames per second

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `start()` | - | `bool` | Start video capture |
| `stop()` | - | `None` | Stop video capture |
| `get_frame()` | - | `Optional[np.ndarray]` | Get latest frame |
| `set_callback()` | `callback: Callable` | `None` | Set frame callback |

### Properties
- `is_running` - Check if stream is active
- `current_frame` - Latest frame

### Usage

```python
from packages.process.video_stream import VideoStream

stream = VideoStream(onvif_client, fps=5)
stream.start()

while stream.is_running:
    frame = stream.get_frame()
    if frame is not None:
        # Process frame
        pass
```

### Implementation

1. Uses separate capture thread
2. Implements frame buffering
3. Supports callback for frame processing
4. Handles camera disconnection gracefully

### Call Flow

```
CameraMonitor
    │
    ▼
VideoStream(onvif_client, fps)
    │
    ▼
VideoStream.start()
    │
    └──► Start capture thread
              │
              ├──► Pull frame from ONVIFClient
              │
              ├──► Store in current_frame
              │
              └──► Call frame_callback (if set)
```
