# HomeGuard Project Directory Structure

```
/workspace/
├── main.py                          # CLI entry point
├── config_app.py                    # Flask web app for face registration
├── monitor_app.py                   # Flask web app for real-time monitoring
├── config.yaml                      # Configuration file
├── requirements.txt                 # Python dependencies
├── README.md                        # Project overview
├── SPEC.md                          # Technical specification
│
└── packages/                       # Main package directory
    ├── camera/
    │   ├── __init__.py
    │   ├── camera_manager.py       # Camera connection management
    │   ├── onvif_client.py          # ONVIF protocol client
    │   └── ptz_controller.py       # PTZ camera control
    │
    ├── config/
    │   ├── __init__.py
    │   └── config_manager.py        # Configuration loading & management
    │
    ├── core/
    │   ├── __init__.py
    │   ├── monitor.py               # Main monitoring orchestration
    │   └── pipeline.py              # Detection pipeline
    │
    ├── detection/
    │   ├── __init__.py
    │   ├── face_detector.py         # Face detection using OpenCV/Mediapipe
    │   ├── face_processor.py       # Face recognition using InsightFace
    │   ├── motion_detector.py       # Motion detection
    │   └── yolo_detector.py         # YOLO person detection
    │
    ├── event/
    │   ├── __init__.py
    │   └── event_monitor.py         # ONVIF event subscription & monitoring
    │
    ├── process/
    │   ├── __init__.py
    │   ├── overlay_renderer.py      # Draw bounding boxes on frames
    │   ├── tracking.py              # Object tracking
    │   └── video_stream.py          # Video stream handling
    │
    ├── storage/
    │   ├── __init__.py
    │   ├── face_database.py         # SQLite face database
    │   ├── face_capture_service.py  # Face image capture service
    │   └── recording_service.py     # Video recording service
    │
    ├── utils/
    │   ├── __init__.py
    │   ├── logger.py                # Logging setup
    │   └── helpers.py               # Helper utilities
    │
    └── tests/
        ├── __init__.py
        ├── test_camera.py           # Camera module tests
        ├── test_config.py           # Config module tests
        ├── test_detection.py        # Detection module tests
        ├── test_integration.py      # Integration tests
        └── test_ptz.py              # PTZ controller tests
```

## Module Dependencies

```
                    ┌─────────────────┐
                    │     main.py     │
                    └────────┬────────┘
                             │
            ┌────────────────┼────────────────┐
            ▼                ▼                ▼
    ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
    │  config_app  │ │ monitor_app  │ │   monitor    │
    └──────┬───────┘ └──────┬───────┘ └──────┬───────┘
           │                │                │
           └────────────────┼────────────────┘
                            ▼
                  ┌──────────────────┐
                  │  Camera Manager  │
                  └────────┬─────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│ ONVIF Client│    │PTZ Controller│    │Video Stream │
└──────┬──────┘    └──────────────┘    └──────┬──────┘
       │                                       │
       └───────────────────┬───────────────────┘
                           ▼
                  ┌──────────────────┐
                  │ Detection Pipeline│
                  └────────┬─────────┘
                           │
      ┌─────────────┬──────┴──────┬─────────────┐
      ▼             ▼             ▼             ▼
┌──────────┐ ┌──────────┐ ┌─────────────┐ ┌──────────┐
│   YOLO   │ │   Face   │ │    Face     │ │  Motion  │
│ Detector │ │ Detector │ │  Processor  │ │ Detector │
└──────────┘ └──────────┘ └─────────────┘ └──────────┘
      │             │             │             │
      └─────────────┴──────┬──────┴─────────────┘
                          ▼
                 ┌─────────────────┐
                 │  Target Tracker │
                 └────────┬────────┘
                          │
                          ▼
                 ┌─────────────────┐
                 │Overlay Renderer │
                 └────────┬────────┘
                          │
        ┌─────────────────┼─────────────────┐
        ▼                 ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│Face Database │  │Recording Svc │  │Face Capture  │
└──────────────┘  └──────────────┘  └──────────────┘
```

## File Summary

| File | Lines | Purpose |
|------|-------|---------|
| main.py | 97 | CLI entry point |
| config_app.py | 870 | Face registration web UI |
| monitor_app.py | 666 | Real-time monitoring web UI |
| camera/camera_manager.py | 92 | Camera connection lifecycle |
| camera/onvif_client.py | ~200 | ONVIF protocol implementation |
| camera/ptz_controller.py | ~150 | PTZ control operations |
| config/config_manager.py | ~300 | YAML config loading |
| core/monitor.py | ~238 | Main orchestration |
| core/pipeline.py | ~285 | Detection pipeline |
| detection/face_detector.py | ~178 | OpenCV face detection |
| detection/face_processor.py | ~200 | InsightFace recognition |
| detection/motion_detector.py | ~150 | Motion detection |
| detection/yolo_detector.py | ~150 | YOLO person detection |
| event/event_monitor.py | ~150 | ONVIF event handling |
| process/overlay_renderer.py | ~265 | Frame annotation |
| process/tracking.py | ~150 | Object tracking |
| process/video_stream.py | ~150 | Video stream handling |
| storage/face_database.py | ~200 | SQLite face storage |
| storage/face_capture_service.py | ~150 | Face capture |
| storage/recording_service.py | ~150 | Video recording |
| utils/logger.py | ~50 | Logging setup |
| utils/helpers.py | ~50 | Helper functions |


## Design Documents

```
design-doc/
├── directory-structure.md
│
└── packages/
    ├── camera/
    │   ├── README.md
    │   ├── camera_manager.md
    │   ├── onvif_client.md
    │   └── ptz_controller.md
    │
    ├── config/
    │   ├── README.md
    │   └── config_manager.md
    │
    ├── core/
    │   ├── README.md
    │   ├── monitor.md
    │   └── pipeline.md
    │
    ├── detection/
    │   ├── README.md
    │   ├── face_detector.md
    │   ├── face_processor.md
    │   ├── motion_detector.md
    │   └── yolo_detector.md
    │
    ├── event/
    │   ├── README.md
    │   └── event_monitor.md
    │
    ├── process/
    │   ├── README.md
    │   ├── video_stream.md
    │   ├── tracking.md
    │   └── overlay_renderer.md
    │
    ├── storage/
    │   ├── README.md
    │   ├── face_database.md
    │   ├── recording_service.md
    │   └── face_capture_service.md
    │
    ├── utils/
    │   ├── README.md
    │   ├── logger.md
    │   └── helpers.md
    │
    └── tests/
        ├── README.md
        ├── test_camera.md
        ├── test_config.md
        ├── test_detection.md
        ├── test_integration.md
        └── test_ptz.md
```
