# monitor.py Design Document

## Overview
Main monitoring orchestration - manages camera monitors and coordinates all monitoring activities.

## Class: CameraMonitor

Monitors a single camera.

### Constructor
```python
CameraMonitor(config: CameraConfig)
```

### Methods

| Method | Return | Description |
|--------|--------|-------------|
| `initialize()` | `bool` | Initialize camera monitoring |
| `start()` | `bool` | Start monitoring |
| `stop()` | `None` | Stop monitoring |
| `process_frame(frame: np.ndarray)` | `None` | Process a frame |

### Properties
- `is_running` - Check if monitor is running

## Class: HomeGuardMonitor

Main system monitor managing multiple cameras.

### Constructor
```python
HomeGuardMonitor(config: AppConfig)
```

### Methods

| Method | Return | Description |
|--------|--------|-------------|
| `start()` | `bool` | Start monitoring system |
| `stop()` | `None` | Stop monitoring system |
| `get_status()` | `dict` | Get system status |

### Properties
- `is_running` - Check if system is running

## Call Flow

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
    │         ├──► YOLODetector.initialize()
    │         ├──► FaceDetector.initialize()
    │         ├──► MotionDetector.initialize()
    │         ├──► DetectionPipeline()
    │         ├──► VideoStream.start()
    │         └──► EventMonitor.start()
    │
    └──► Start processing threads
```
