# tracking.py Design Document

## Overview
Object tracking using IoU (Intersection over Union) algorithm.

## Class: Tracklet

Object tracklet for tracking across frames.

### Fields
- `detection: Detection` - Current detection
- `track_id: int` - Unique track ID
- `age: int` - Frames since first detection
- `hits: int` - Number of detections matched
- `miss_count: int` - Consecutive frames without match

## Class: TargetTracker

Simple IoU-based target tracker.

### Constructor
```python
TargetTracker(iou_threshold: float = 0.3, max_age: int = 30)
```

**Parameters:**
- `iou_threshold` - IoU threshold for matching (default: 0.3)
- `max_age` - Maximum frames to keep lost target (default: 30)

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `update()` | `detections: list[Detection]` | `list[Tracklet]` | Update tracklets with new detections |
| `get_active()` | - | `list[Tracklet]` | Get active tracklets |
| `reset()` | - | `None` | Reset all tracklets |

### Algorithm

1. Match new detections with existing tracklets using IoU
2. Update matched tracklets with new detection
3. Create new tracklets for unmatched detections
4. Mark unmatched tracklets as missed
5. Remove tracklets exceeding max_age

### Usage

```python
from packages.process.tracking import TargetTracker

tracker = TargetTracker(iou_threshold=0.3, max_age=30)

# In detection loop
detections = yolo_detector.detect(frame)
tracklets = tracker.update(detections)

for tracklet in tracklets:
    print(f"Track {tracklet.track_id}: {tracklet.detection.bbox}")
```

### IoU Calculation

```
IoU = Intersection / Union

    ┌─────────────┐
    │   Det A    │
    │ ┌─────────┐ │
    │ │  Over   │ │
    │ │  lap   │ │
    │ └─────────┘ │
    │   ┌───────┐ │
    │   │ Det B │ │
    │   └───────┘ │
    └─────────────┘
```
