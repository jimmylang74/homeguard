# HomeGuard - Smart Home Monitoring System

A comprehensive smart home monitoring system with real-time video processing, face detection/recognition, motion detection, and PTZ (Pan-Tilt-Zoom) camera control.

## Features

- **Multi-Camera Support**: Manage multiple IP cameras simultaneously (up to 4 concurrent)
- **ONVIF Protocol**: Full ONVIF Profile S support for standard camera control
- **PTZ Control**: Pan-Tilt-Zoom control for compatible cameras
- **Face Detection**: Real-time face detection with frontal face validation
- **Face Recognition**: Face recognition using InsightFace
- **Motion Detection**: Configurable motion detection with threshold control
- **Object Detection**: YOLO-based person detection
- **Video Recording**: Continuous and event-triggered video recording
- **Face Capture**: Automatic face capture and storage
- **Event Monitoring**: Real-time event subscription and alerting
- **Web UI**: Flask-based web interface for configuration and monitoring

## Architecture

```
packages/
├── camera/         # Camera management, ONVIF, PTZ control
├── config/        # Configuration management
├── core/          # Core monitoring and detection pipeline
├── detection/     # Face detection, motion detection, YOLO
├── event/         # Event monitoring
├── process/       # Video stream processing, tracking, rendering
├── storage/       # Face database, recording services
├── tests/         # Unit and integration tests
└── utils/         # Logging, helper functions
```

## Requirements

- Python 3.8+
- OpenCV 4.x
- PyYAML
- Loguru
- Flask
- NumPy
- InsightFace
- Ultralytics (YOLO)
- onvif-zeep-async

See `requirements.txt` for full dependencies.

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Or using virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

## Configuration

Create a configuration file (see `config.yaml` for reference):

```yaml
system:
  log_level: INFO
  log_file: /var/log/homeguard/homeguard.log

global:
  max_concurrent_cameras: 4
  temp_dir: /tmp/homeguard
  cleanup_days: 30

cameras:
  - id: camera_001
    name: Front Door
    ip: 192.168.1.100
    port: 8080
    username: admin
    password: admin123
    onvif:
      enabled: true
      profile_s: true
      ptz: true
      event_subscription: true
    detection:
      person_confidence: 0.5
      face_confidence: 0.7
      min_face_size: 80
    recording:
      enabled: true
      pre_buffer: 5
      post_buffer: 10
      output_dir: /var/lib/homeguard/recordings
    face_capture:
      enabled: true
      output_dir: /var/lib/homeguard/faces
      save_original: true
```

## Usage

### Command Line Interface

```bash
# Run with default configuration
python main.py

# Specify custom config file
python main.py -c /path/to/config.yaml

# Set log level
python main.py -l DEBUG

# Create sample configuration
python main.py --create-config /path/to/config.yaml
```

### Web Interface

#### Config App (Face Registration)
```bash
python config_app.py
# Access at http://localhost:5001
```

#### Monitor App (Real-time Monitoring)
```bash
python monitor_app.py
# Access at http://localhost:5000
```

## Testing

```bash
# Run all tests
pytest packages/tests/

# Run specific test file
pytest packages/tests/test_camera.py

# Run with coverage
pytest packages/tests/ --cov=packages
```

## Project Structure

| Directory | Description |
|-----------|-------------|
| `packages/camera/` | Camera connection management, ONVIF client, PTZ controller |
| `packages/config/` | YAML configuration loading and validation |
| `packages/core/` | Main monitoring orchestration, detection pipeline |
| `packages/detection/` | Face detection, motion detection, YOLO object detection |
| `packages/event/` | Event subscription and monitoring |
| `packages/process/` | Video stream processing, object tracking, overlay rendering |
| `packages/storage/` | Face database, recording service, face capture service |
| `packages/utils/` | Logging setup, helper functions |
| `packages/tests/` | Unit and integration tests |

## Key Components

### Camera Manager
Manages connections to multiple IP cameras with ONVIF support and PTZ control.

### Detection Pipeline
Orchestrates face detection, motion detection, and YOLO object detection in real-time.

### Face Processor
Handles face recognition using InsightFace for face matching and identification.

### Storage Services
- **Face Database**: SQLite-based face storage with embedding vectors
- **Recording Service**: Video recording with pre/post buffer support
- **Face Capture Service**: Automatic face image capture and storage

## License

MIT License

## Contributing

Contributions are welcome! Please submit pull requests or open issues for bugs and feature requests.
