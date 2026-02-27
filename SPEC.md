# HomeGuard - Technical Specification

## Overview

HomeGuard is a smart home monitoring system that provides real-time video processing, face detection/recognition, motion detection, and PTZ camera control. The system is designed to work with IP cameras supporting the ONVIF protocol.

## System Architecture

### High-Level Components

```
┌─────────────────────────────────────────────────────────────┐
│                     HomeGuard System                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │  Main CLI   │  │ Config App  │  │ Monitor App │          │
│  │  (main.py)  │  │(config_app) │  │(monitor_app)│          │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘          │
│         │                │                │                  │
│         └────────────────┼────────────────┘                  │
│                          ▼                                   │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Core Monitor (monitor.py)              │    │
│  │         Orchestrates all monitoring tasks            │    │
│  └─────────────────────────┬───────────────────────────┘    │
│                            │                                 │
│         ┌──────────────────┼──────────────────┐              │
│         ▼                  ▼                  ▼              │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐         │
│  │   Camera    │   │  Detection  │   │   Storage   │         │
│  │  Manager    │   │  Pipeline   │   │  Services   │         │
│  └─────────────┘   └─────────────┘   └─────────────┘         │
└─────────────────────────────────────────────────────────────┘
```

### Module Responsibilities

| Module | Responsibility |
|--------|---------------|
| `camera/` | Camera connections, ONVIF protocol, PTZ control |
| `config/` | Configuration loading, validation, management |
| `core/` | Main orchestration, detection pipeline |
| `detection/` | Face detection, motion detection, YOLO detection |
| `event/` | Event subscription, monitoring |
| `process/` | Video stream processing, tracking, rendering |
| `storage/` | Face database, video recording, face capture |
| `utils/` | Logging, helper utilities |

## Configuration Specification

### Configuration Data Classes

```python
# System-level configuration
SystemConfig:
  - log_level: str (DEBUG, INFO, WARNING, ERROR)
  - log_file: str (path to log file)

# Global settings
GlobalConfig:
  - max_concurrent_cameras: int (default: 4)
  - temp_dir: str (temporary file directory)
  - cleanup_days: int (days to keep temp files)

# ONVIF configuration per camera
ONVIFConfig:
  - enabled: bool
  - profile_s: bool (use ONVIF Profile S)
  - ptz: bool (enable PTZ control)
  - event_subscription: bool

# Polling configuration (fallback when ONVIF not available)
PollingConfig:
  - enabled: bool
  - fps: int (frames per second)
  - motion_threshold: int

# Detection configuration
DetectionConfig:
  - person_confidence: float (YOLO confidence threshold)
  - face_confidence: float (face detection threshold)
  - min_face_size: int (minimum face size in pixels)

# Recording configuration
RecordingConfig:
  - enabled: bool
  - pre_buffer: int (seconds to keep before event)
  - post_buffer: int (seconds to keep after event)
  - output_dir: str

# Face capture configuration
FaceCaptureConfig:
  - enabled: bool
  - output_dir: str
  - save_original: bool

# Per-camera configuration
CameraConfig:
  - id: str
  - name: str
  - ip: str
  - port: int
  - username: str
  - password: str
  - onvif: ONVIFConfig
  - polling: PollingConfig
  - detection: DetectionConfig
  - recording: RecordingConfig
  - face_capture: FaceCaptureConfig
```

## Detection Pipeline Specification

### Processing Flow

```
Video Frame
    │
    ▼
┌─────────────────┐
│  Motion Detector │ ───► Motion Result
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  YOLO Detector  │ ───► Person Detections
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Face Detector  │ ───► Face Detections
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Face Processor  │ ───► Recognized Faces
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Target Tracker  │ ───► Tracked Targets
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│Overlay Renderer│ ───► Annotated Frame
└─────────────────┘
```

### Detection Classes

```python
@dataclass
class Detection:
    """YOLO detection result."""
    bbox: tuple[int, int, int, int]  # x1, y1, x2, y2
    confidence: float
    class_id: int
    class_name: str

@dataclass
class FaceDetection:
    """Face detection result."""
    bbox: tuple[int, int, int, int]
    confidence: float
    is_frontal: bool
    landmarks: Optional[dict]

@dataclass
class MotionResult:
    """Motion detection result."""
    has_motion: bool
    motion_score: float
    motion_mask: np.ndarray

@dataclass
class RecognizedFace:
    """Face with recognition result."""
    bbox: tuple[int, int, int, int]
    confidence: float
    is_frontal: bool
    name: str
    distance: float
```

## Camera Management Specification

### ONVIF Client

- **Connection**: SOAP-based ONVIF protocol communication
- **Authentication**: WS-UsernameToken authentication
- **Capabilities Discovery**: Query camera capabilities on connect
- **Profile Management**: Get and manage media profiles
- **PTZ Control**: Pan, tilt, zoom operations with presets

### PTZ Controller

- **Continuous Move**: Continuous pan/tilt/zoom movement
- **Absolute Move**: Move to absolute position
- **Relative Move**: Move relative to current position
- **Presets**: Save and recall camera presets
- **Auto-Tracking**: Follow detected targets

## Storage Specification

### Face Database

- **Backend**: SQLite
- **Schema**:
  - `faces` table: id, name, embedding (vector), image_path, created_at
  - Index on embedding for fast similarity search
- **Operations**:
  - Add face (with embedding)
  - Find similar faces (cosine similarity)
  - Delete face
  - List all faces

### Recording Service

- **Format**: MP4 (H.264)
- **Buffering**: Pre-event and post-event buffer
- **Naming**: `{camera_id}_{timestamp}.mp4`
- **Cleanup**: Auto-delete files older than `cleanup_days`

### Face Capture Service

- **Trigger**: On face detection with sufficient confidence
- **Storage**: JPEG images in configured directory
- **Naming**: `{camera_id}_{face_id}_{timestamp}.jpg`

## API Specification

### Flask Web APIs

#### Config App (Port 5001)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Render configuration page |
| `/api/cameras` | GET | List all cameras |
| `/api/cameras` | POST | Add new camera |
| `/api/cameras/<id>` | PUT | Update camera |
| `/api/cameras/<id>` | DELETE | Delete camera |
| `/api/faces` | GET | List registered faces |
| `/api/faces` | POST | Register new face |
| `/api/faces/<id>` | DELETE | Delete face |
| `/api/capture` | POST | Capture face from camera |

#### Monitor App (Port 5000)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Render monitoring page |
| `/video/<camera_id>` | GET | MJPEG video stream |
| `/api/status` | GET | System status |
| `/api/recordings` | GET | List recordings |
| `/api/recordings/<id>` | DELETE | Delete recording |

## Event System Specification

### Event Types

- `motion_started`: Motion detected
- `motion_ended`: Motion stopped
- `person_detected`: Person detected in frame
- `face_detected`: Face detected
- `face_recognized`: Known face recognized
- `recording_started`: Recording started
- `recording_stopped`: Recording stopped

### Event Subscription

- ONVIF event tokens for push-based events
- Polling fallback for cameras without ONVIF events
- Async event handling with threading

## Error Handling

### Logging

- All modules use `loguru` for structured logging
- Log levels: DEBUG, INFO, WARNING, ERROR
- File rotation for log files
- Exception traces with context

### Recovery

- Camera disconnection: Auto-reconnect with exponential backoff
- Detection failures: Log and continue processing
- Storage failures: Queue and retry

## Performance Considerations

- **Concurrent Cameras**: Maximum 4 by default (configurable)
- **Frame Processing**: Per-camera processing threads
- **Detection Batching**: Batch frames for efficient detection
- **Async I/O**: Non-blocking video capture and storage
- **Memory Management**: Frame buffer limits, cleanup of old data

## Security Considerations

- Credentials stored in configuration file (should be secured)
- No built-in authentication for web interfaces (add reverse proxy)
- HTTPS recommended for production deployment
- Secure ONVIF authentication

## Testing Strategy

### Unit Tests

- ConfigManager: Configuration loading and validation
- CameraManager: Camera connection management
- Detectors: Face, motion, YOLO detection
- Storage: Face database operations

### Integration Tests

- Full detection pipeline
- Camera connection and streaming
- Recording workflow
- Web API endpoints

## Future Enhancements

- [ ] User authentication for web interfaces
- [ ] Mobile push notifications
- [ ] Cloud storage integration
- [ ] RTSP support
- [ ] Multiple detection models
- [ ] Custom detection zones
- [ ] Scheduled recording
- [ ] Multi-threaded face recognition
