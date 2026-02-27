# ptz_controller.py Design Document

## Overview
PTZ (Pan-Tilt-Zoom) controller for camera movement control.

## Classes

### PTZPosition

Normalized PTZ position.

**Fields:**
- `pan: float` - Pan position (-1 to 1)
- `tilt: float` - Tilt position (-1 to 1)
- `zoom: float` - Zoom position

### TargetPosition

Target position in frame coordinates.

**Fields:**
- `x, y` - Top-left corner
- `width, height` - Dimensions
- `center_x, center_y` - Center point

### PTZController

PTZ camera controller.

## Constructor
```python
PTZController(
    onvif_client: ONVIFClient,
    frame_width: int = 1920,
    frame_height: int = 1080
)
```

## Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `continuous_move()` | `pan, tilt, zoom` | `None` | Continuous movement |
| `absolute_move()` | `position: PTZPosition` | `None` | Absolute move |
| `relative_move()` | `pan, tilt, zoom` | `None` | Relative move |
| `stop()` | - | `None` | Stop movement |
| `set_preset()` | `preset_token: str` | `bool` | Save preset |
| `goto_preset()` | `preset_token: str` | `bool` | Go to preset |
| `track_target()` | `target: TargetPosition` | `None` | Track target |
| `stop_tracking()` | - | `None` | Stop tracking |

### Usage

```python
from packages.camera.ptz_controller import PTZController

controller = PTZController(onvif_client)
controller.continuous_move(pan=0.5, tilt=0.3, zoom=1.0)

target = TargetPosition(x=100, y=100, width=50, height=50, center_x=125, center_y=125)
controller.track_target(target)
```
