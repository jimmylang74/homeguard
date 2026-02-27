# recording_service.py Design Document

## Overview
Video recording service for saving footage to local storage.

## Class: VideoRecorder

Video recorder for saving footage.

### Constructor
```python
VideoRecorder(
    output_dir: str,
    camera_id: str,
    fps: int = 25,
    codec: str = "mp4v",
    pre_buffer_frames: int = 0
)
```

**Parameters:**
- `output_dir` - Output directory path
- `camera_id` - Camera identifier
- `fps` - Frames per second (default: 25)
- `codec` - Video codec (default: mp4v)
- `pre_buffer_frames` - Pre-buffer frame count

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `start()` | `frame_width`, `frame_height` | `bool` | Start recording |
| `stop()` | - | `None` | Stop recording |
| `write()` | `frame: np.ndarray` | `None` | Write frame |
| `is_recording()` | - | `bool` | Check recording status |

### Class: RecordingService

Service managing multiple video recorders.

### Constructor
```python
RecordingService(config: RecordingConfig, camera_id: str)
```

**Parameters:**
- `config` - Recording configuration
- `camera_id` - Camera identifier

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `start_recording()` | `frame_width`, `frame_height` | `bool` | Start recording |
| `stop_recording()` | - | `None` | Stop recording |
| `on_motion_start()` | - | `None` | Handle motion start |
| `on_motion_end()` | - | `None` | Handle motion end |
| `get_recordings()` | - | `list[str]` | Get recording files |

### Usage

```python
from packages.storage.recording_service import RecordingService

service = RecordingService(recording_config, "camera_001")
service.start_recording(1920, 1080)

# In frame loop
service.write(frame)

# On motion event
service.on_motion_start()
service.on_motion_end()
service.stop_recording()
```

### File Naming

Format: `{camera_id}_{timestamp}.mp4`

Example: `camera_001_20240115_143022.mp4`

### Buffering

- **Pre-buffer**: Keeps N frames in memory before recording starts
- **Post-buffer**: Continues recording N seconds after event ends
