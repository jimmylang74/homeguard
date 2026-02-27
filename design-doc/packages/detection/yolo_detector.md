# yolo_detector.py Design Document

## Overview
YOLOv8 object detector for person detection.

## Class: Detection

Object detection result.

### Fields
- `class_id: int` - Class ID
- `class_name: str` - Class name
- `confidence: float` - Detection confidence
- `bbox: tuple[int, int, int, int]` - Bounding box (x1, y1, x2, y2)
- `center: tuple[int, int]` - Center point

## Class: YOLODetector

YOLOv8 object detector.

### Constructor
```python
YOLODetector(model_name: str = "yolov8n.pt", confidence: float = 0.5)
```

**Parameters:**
- `model_name` - YOLO model name (default: yolov8n.pt)
- `confidence` - Confidence threshold (default: 0.5)

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `initialize()` | - | `bool` | Initialize YOLO model |
| `detect(frame: np.ndarray)` | `frame` | `list[Detection]` | Detect objects in frame |
| `detect_persons()` | `frame: np.ndarray` | `list[Detection]` | Detect only persons |

### Constants
- `PERSON_CLASS_ID = 0` - COCO class ID for person

### Usage

```python
from packages.detection.yolo_detector import YOLODetector

detector = YOLODetector(model_name="yolov8n.pt", confidence=0.5)
detector.initialize()

detections = detector.detect(frame)
persons = detector.detect_persons(frame)

for person in persons:
    print(f"Person at {person.bbox}, confidence: {person.confidence}")
```

### Implementation Details

1. Uses Ultralytics YOLOv8
2. Filters for PERSON_CLASS_ID (0) when using detect_persons()
3. Returns center point coordinates in addition to bbox
4. Supports custom model files
