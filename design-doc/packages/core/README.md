# Core Module Design Document

## Overview

The core module provides the main monitoring orchestration and detection pipeline.

## Files

| File | Purpose |
|------|---------|
| `monitor.py` | Main monitoring orchestration |
| `pipeline.py` | Detection pipeline |

---

## monitor.py

### Purpose
Main monitoring orchestration. Manages camera monitors, detection pipelines, and coordinates all monitoring activities.

### Classes

#### CameraMonitor
Monitors a single camera.

**Constructor Parameters:**
- `config: CameraConfig` - Camera configuration

**Methods:**
| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `initialize()` | - | `bool` | Initialize camera monitoring |
| `start()` | - | `bool` | Start monitoring |
| `stop()` | - | `None` | Stop monitoring |
| `process_frame()` | `frame: np.ndarray` | `None` | Process a frame |

**Properties:**
- `is_running` - Check if monitor is running

#### HomeGuardMonitor
Main system monitor managing multiple cameras.

**Constructor Parameters:**
- `config: AppConfig` - Application configuration

**Methods:**
| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `start()` | - | `bool` | Start monitoring system |
| `stop()` | - | `None` | Stop monitoring system |
| `get_status()` | - | `dict` | Get system status |

**Properties:**
- `is_running` - Check if system is running

### Call Flow

```
main.py
    │
    ▼
HomeGuardMonitor(config)
    │
    ├──► For each camera:
    │         │
    │         ▼
    │    CameraMonitor(camera_config)
    │         │
    │         ├──► CameraConnection.connect()
    │         │
    │         ├──► YOLODetector.initialize()
    │         │
    │         ├──► FaceDetector.initialize()
    │         │
    │         ├──► MotionDetector.initialize()
    │         │
    │         ├──► DetectionPipeline()
    │         │
    │         ├──► VideoStream.start()
    │         │
    │         └──► EventMonitor.start()
    │
    └──► Start processing threads
```

---

## pipeline.py

### Purpose
Detection pipeline that orchestrates face detection, motion detection, YOLO object detection, and face recognition.

### Classes

#### RecognizedFace
Face with recognition result.

**Fields:**
- `bbox: tuple[int, int, int, int]` - Bounding box
- `confidence: float` - Detection confidence
- `is_frontal: bool` - Is frontal face
- `name: str` - Recognized name
- `distance: float` - Face match distance

#### DetectionPipeline
Main detection pipeline.

**Constructor Parameters:**
- `camera_config: CameraConfig` - Camera configuration
- `yolo_detector: YOLODetector` - YOLO detector
- `face_detector: FaceDetector` - Face detector
- `face_processor: FaceProcessor` - Face processor
- `motion_detector: MotionDetector` - Motion detector

**Methods:**
| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `process_frame()` | `frame: np.ndarray` | `PipelineResult` | Process frame |
| `set_trackers()` | `trackers: dict` | `None` | Set object trackers |

### Data Flow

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

### Dependencies

```
core/pipeline.py
├── detection/yolo_detector.py
├── detection/face_detector.py
├── detection/face_processor.py
├── detection/motion_detector.py
├── process/tracking.py
├── process/overlay_renderer.py
├── storage/face_database.py
└── storage/face_capture_service.py
```
