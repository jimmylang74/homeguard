# pipeline.py Design Document

## Overview
Detection pipeline that orchestrates face detection, motion detection, YOLO object detection, and face recognition.

## Class: RecognizedFace

Face with recognition result.

### Fields
- `bbox: tuple[int, int, int, int]` - Bounding box (x1, y1, x2, y2)
- `confidence: float` - Detection confidence
- `is_frontal: bool` - Is frontal face
- `name: str` - Recognized name
- `distance: float` - Face match distance

## Class: DetectionPipeline

Main detection pipeline.

### Constructor
```python
DetectionPipeline(
    camera_config: CameraConfig,
    yolo_detector: YOLODetector,
    face_detector: FaceDetector,
    face_processor: FaceProcessor,
    motion_detector: MotionDetector
)
```

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `process_frame()` | `frame: np.ndarray` | `PipelineResult` | Process frame through pipeline |
| `set_trackers()` | `trackers: dict` | `None` | Set object trackers |

## Data Flow

```
Frame Input
    │
    ▼
MotionDetector.detect()
    │
    ▼
YOLODetector.detect() → Person Detections
    │
    ▼
FaceDetector.detect() → Face Detections
    │
    ▼
FaceProcessor.recognize() → Recognized Faces
    │
    ▼
TargetTracker.update() → Tracked Objects
    │
    ▼
OverlayRenderer.render() → Annotated Frame
```

## Dependencies

- `detection/yolo_detector.py` - YOLO person detection
- `detection/face_detector.py` - Face detection
- `detection/face_processor.py` - Face recognition
- `detection/motion_detector.py` - Motion detection
- `process/tracking.py` - Object tracking
- `process/overlay_renderer.py` - Frame annotation
- `storage/face_database.py` - Face database
- `storage/face_capture_service.py` - Face capture
