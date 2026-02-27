# monitor_app.py Design Document

## Overview
Flask web application for real-time video monitoring with face recognition.

## Purpose
Provides web interface for:
1. Real-time video streaming with face recognition
2. Local video recording
3. Multi-camera support

## Application Structure

### Flask App
- **Port:** 5000 (default)
- **Secret Key:** "homeguard-monitor-secret"

### Global State
```python
_monitor = None                    # HomeGuardMonitor instance
_camera_configs = {}               # Camera configurations
_frame_buffers = {}                # Frame buffers per camera
_frame_locks = {}                  # Frame locks per camera
_recording_services = {}           # Recording services per camera
_face_database = None              # Face database singleton
```

## Classes

### VideoStreamProcessor
Processes video stream with detection and recognition.

**Constructor:**
```python
VideoStreamProcessor(camera_id: str)
```

**Methods:**
| Method | Description |
|--------|-------------|
| `_load_known_faces()` | Load known faces from database |
| `initialize()` | Initialize detection components |
| `start()` | Start processing video |
| `stop()` | Stop processing |
| `_process_loop()` | Main processing loop |

**Components:**
- YOLODetector (person detection)
- FaceDetector (face detection)
- FaceProcessor (face recognition)
- OverlayRenderer (draw annotations)
- RecordingService (video recording)

## Web Routes

### Pages
| Route | Method | Description |
|-------|--------|-------------|
| `/` | GET | Main monitoring page |

### API Endpoints
| Route | Method | Description |
|-------|--------|-------------|
| `/video/<camera_id>` | GET | MJPEG video stream |
| `/api/status` | GET | System status |
| `/api/recordings` | GET | List recordings |
| `/api/recordings/<id>` | DELETE | Delete recording |
| `/api/camera/<camera_id>/start` | POST | Start camera |
| `/api/camera/<camera_id>/stop` | POST | Stop camera |
| `/api/camera/<camera_id>/record` | POST | Toggle recording |

## Video Stream Processing

### Frame Flow
```
Camera → ONVIF Client → VideoStreamProcessor
                              │
                              ├──► YOLO Detector (persons)
                              │
                              ├──► Face Detector
                              │
                              ├──► Face Processor (recognition)
                              │
                              ├──► Overlay Renderer
                              │
                              └──► MJPEG Response
```

### Detection Pipeline
1. Get frame from camera
2. Run YOLO person detection
3. Run face detection
4. Run face recognition against known faces
5. Draw bounding boxes and labels
6. Save annotated frame to buffer
7. Stream via MJPEG

## Usage

```bash
# Start monitor app
python monitor_app.py

# Access web interface
http://localhost:5000
```

## Configuration

- Config path: `HOMEGUARD_CONFIG` env or `/workspace/homeguard/config.yaml`
- Recordings: `/var/lib/homeguard/recordings`
- Face database: `data/faces.db`

## Dependencies

- Flask
- OpenCV (cv2)
- NumPy
- packages.camera.camera_manager
- packages.config.config_manager
- packages.core.monitor
- packages.core.pipeline
- packages.detection.face_detector
- packages.detection.face_processor
- packages.detection.yolo_detector
- packages.process.overlay_renderer
- packages.storage.face_database
- packages.storage.recording_service
