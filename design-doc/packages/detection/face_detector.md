# face_detector.py Design Document

## Overview
Face detector using OpenCV DNN or MediaPipe for frontal face detection.

## Class: FaceDetection

Face detection result.

### Fields
- `bbox: tuple[int, int, int, int]` - Bounding box (x1, y1, x2, y2)
- `confidence: float` - Detection confidence
- `is_frontal: bool` - Is frontal face
- `landmarks: Optional[dict]` - Face landmarks

## Class: FaceDetector

Face detector using OpenCV DNN or MediaPipe.

### Constructor
```python
FaceDetector(confidence: float = 0.7, min_face_size: int = 80)
```

**Parameters:**
- `confidence` - Detection confidence threshold
- `min_face_size` - Minimum face size in pixels

### Methods

| Method | Return | Description |
|--------|--------|-------------|
| `initialize()` | `bool` | Initialize face detector |
| `detect(frame: np.ndarray)` | `list[FaceDetection]` | Detect faces in frame |
| `detect_raw(frame: np.ndarray)` | `list[FaceDetection]` | Raw detection without frontal check |

### Usage

```python
from packages.detection.face_detector import FaceDetector

detector = FaceDetector(confidence=0.7, min_face_size=80)
detector.initialize()

faces = detector.detect(frame)
for face in faces:
    print(f"Face at {face.bbox}, confidence: {face.confidence}, frontal: {face.is_frontal}")
```

### Implementation Details

1. Tries OpenCV DNN face detector first (CAFFE model)
2. Falls back to MediaPipe if DNN not available
3. Validates frontal face using yaw/pitch angles
4. Threshold: 30 degrees for both yaw and pitch
