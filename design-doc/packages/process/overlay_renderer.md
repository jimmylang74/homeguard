# overlay_renderer.py Design Document

## Overview
Overlay renderer for drawing bounding boxes and annotations on video frames.

## Class: RenderOptions

Rendering options for overlay.

### Fields
- `person_color: tuple[int, int, int]` - Person bounding box color (BGR)
- `face_color: tuple[int, int, int]` - Face bounding box color (BGR)
- `tracked_color: tuple[int, int, int]` - Tracked object color (BGR)
- `line_thickness: int` - Line thickness
- `font_scale: float` - Font scale for text
- `show_confidence: bool` - Show confidence scores
- `show_labels: bool` - Show class labels
- `show_track_id: bool` - Show track IDs

## Class: OverlayRenderer

Renders bounding boxes and annotations on frames.

### Constructor
```python
OverlayRenderer(options: RenderOptions = None)
```

**Parameters:**
- `options` - Render options (uses defaults if None)

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `render()` | `frame: np.ndarray`, ` detections: list`, `faces: list`, `tracklets: list` | `np.ndarray` | Render all overlays |
| `draw_detection()` | `frame`, `detection` | `np.ndarray` | Draw single detection |
| `draw_face()` | `frame`, `face` | `np.ndarray` | Draw face bounding box |
| `draw_tracklet()` | `frame`, `tracklet` | `np.ndarray` | Draw tracked object |

### Usage

```python
from packages.process.overlay_renderer import OverlayRenderer, RenderOptions

options = RenderOptions(
    person_color=(0, 0, 255),  # Red
    face_color=(0, 255, 0),   # Green
    line_thickness=2,
    show_confidence=True
)

renderer = OverlayRenderer(options)
annotated = renderer.render(frame, detections, faces, tracklets)
```

### Default Colors

| Type | Color (BGR) |
|------|-------------|
| Person | (0, 0, 255) - Red |
| Face | (0, 255, 0) - Green |
| Tracked | (255, 0, 0) - Blue |
| Motion | (255, 255, 0) - Yellow |

### Draw Information

- Bounding boxes with class label
- Confidence score (if enabled)
- Track ID (if tracking enabled)
- Face name (if recognized)
