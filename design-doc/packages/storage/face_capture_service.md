# face_capture_service.py Design Document

## Overview
Service for capturing and saving face images from video frames.

## Class: FaceCaptureService

Service for capturing face images.

### Constructor
```python
FaceCaptureService(
    output_dir: str,
    save_original: bool = True,
    max_faces_per_event: int = 10
)
```

**Parameters:**
- `output_dir` - Output directory for face images
- `save_original` - Save original frame with face (default: True)
- `max_faces_per_event` - Max faces per capture event (default: 10)

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `capture_faces()` | `camera_id`, `frame`, `faces`, `min_size` | `list[str]` | Capture face images |
| `get_captured_count()` | `camera_id: str` | `int` | Get capture count |
| `reset_counter()` | `camera_id: str` | `None` | Reset capture counter |

### Usage

```python
from packages.storage.face_capture_service import FaceCaptureService
from packages.detection.face_detector import FaceDetection

service = FaceCaptureService(
    output_dir="/var/lib/homeguard/faces",
    save_original=True
)

# In detection loop
faces = face_detector.detect(frame)
if faces:
    saved_files = service.capture_faces("camera_001", frame, faces)
    print(f"Saved {len(saved_files)} face images")
```

### File Naming

Format: `{camera_id}_{face_index}_{timestamp}.jpg`

Example: `camera_001_0_20240115_143022.jpg`

### Capture Logic

1. Filter faces by minimum size
2. Crop face region from frame
3. Save face image
4. Optionally save original frame with face bounding box
5. Track capture count per camera
