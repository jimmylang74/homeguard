# motion_detector.py Design Document

## Overview
Motion detector using frame differencing algorithm.

## Class: MotionResult

Motion detection result.

### Fields
- `has_motion: bool` - Whether motion detected
- `motion_regions: list[tuple[int, int, int, int]]` - List of motion bounding boxes
- `motion_ratio: float` - Ratio of motion pixels to total pixels

## Class: MotionDetector

Motion detector using frame differencing.

### Constructor
```python
MotionDetector(threshold: int = 30, min_area: int = 500)
```

**Parameters:**
- `threshold` - Binary threshold for diff image (default: 30)
- `min_area` - Minimum connected component area (default: 500)

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `initialize()` | - | `None` | Initialize detector |
| `detect(frame: np.ndarray)` | `frame` | `MotionResult` | Detect motion in frame |
| `reset()` | - | `None` | Reset previous frame |

### Usage

```python
from packages.detection.motion_detector import MotionDetector

detector = MotionDetector(threshold=30, min_area=500)
detector.initialize()

result = detector.detect(frame)
if result.has_motion:
    print(f"Motion detected in {len(result.motion_regions)} regions")
```

### Algorithm

1. Convert frame to grayscale
2. Apply Gaussian blur to reduce noise
3. Compute absolute difference with previous frame
4. Apply threshold to create binary mask
5. Find connected components
6. Filter by minimum area
7. Return motion regions and ratio
