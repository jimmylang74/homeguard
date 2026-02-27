# config_app.py Design Document

## Overview
Flask web application for face registration and camera configuration.

## Purpose
Provides web interface for:
1. Configure IP Camera settings (ONVIF, PTZ)
2. Register faces by capturing from camera
3. Manage face database

## Application Structure

### Flask App
- **Port:** 5001 (default)
- **Secret Key:** "homeguard-face-config-secret"

### Global State
```python
_config_manager = None          # ConfigManager instance
_face_database = None            # FaceDatabase singleton
_face_processor = None            # FaceProcessor singleton
_camera_connection = None         # Current camera connection
_current_frame = None            # Current frame from camera
_frame_lock = threading.Lock()   # Frame lock
```

## Singleton Functions

### get_face_processor()
Get or create FaceProcessor singleton.

**Returns:** FaceProcessor

### get_face_database()
Get or create FaceDatabase singleton.

**Returns:** FaceDatabase

### get_config_manager()
Get or create ConfigManager singleton.

**Returns:** ConfigManager

## Core Functions

### connect_camera()
Connect to IP camera.

**Parameters:**
- `ip: str` - Camera IP address
- `port: int` - Camera port
- `username: str` - Camera username
- `password: str` - Camera password

**Returns:** bool (success/failure)

### capture_frame_from_camera()
Capture frame from connected camera.

**Returns:** numpy.ndarray or None

## Web Routes

### Pages
| Route | Method | Description |
|-------|--------|-------------|
| `/` | GET | Main configuration page |

### API Endpoints
| Route | Method | Description |
|-------|--------|-------------|
| `/api/cameras` | GET | List all cameras |
| `/api/cameras` | POST | Add new camera |
| `/api/cameras/<id>` | PUT | Update camera |
| `/api/cameras/<id>` | DELETE | Delete camera |
| `/api/camera/connect` | POST | Connect to camera |
| `/api/camera/disconnect` | POST | Disconnect camera |
| `/api/camera/frame` | GET | Get current frame |
| `/api/faces` | GET | List registered faces |
| `/api/faces` | POST | Register new face |
| `/api/faces/<id>` | GET | Get face details |
| `/api/faces/<id>` | DELETE | Delete face |
| `/api/capture` | POST | Capture face from camera |

## Face Registration Flow

```
1. User enters camera credentials
2. POST /api/camera/connect
3. System connects to ONVIF camera
4. User captures frame from camera
5. GET /api/camera/frame
6. User selects face region (or auto-detect)
7. POST /api/faces with name and image
8. System extracts embedding and saves to database
```

## Face Capture Process

1. Connect to camera
2. Get current frame
3. Run face detection
4. Extract face region
5. Extract embedding using FaceProcessor
6. Save to FaceDatabase with name

## Usage

```bash
# Start config app
python config_app.py

# Access web interface
http://localhost:5001
```

## Configuration

- Database: `data/faces.db`
- Camera credentials stored in config

## Dependencies

- Flask
- OpenCV (cv2)
- NumPy
- PyYAML
- packages.camera.camera_manager
- packages.config.config_manager
- packages.detection.face_processor
- packages.storage.face_database
