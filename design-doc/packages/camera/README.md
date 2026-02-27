# Camera Module Design Document

## Overview

The camera module provides camera connection management for both IP cameras (ONVIF) and USB cameras, including PTZ control for IP cameras.

## Files

| File | Purpose |
|------|---------|
| `camera_manager.py` | Camera connection lifecycle management |
| `onvif_client.py` | ONVIF protocol implementation (IP Camera) |
| `ptz_controller.py` | PTZ camera control |
| `usb_camera.py` | USB camera support (OpenCV) |

## Camera Types

### IP Camera
- Uses ONVIF protocol
- Supports PTZ (Pan-Tilt-Zoom)
- Remote network access
- Configuration: `camera_type: "ip"`

### USB Camera
- Uses OpenCV VideoCapture
- Local camera connection
- No PTZ support
- Configuration: `camera_type: "usb"`

## Module Dependencies

```
camera/
├── camera_manager.py ──► onvif_client.py
│                        ──► usb_camera.py
│                        ──► ptz_controller.py
│                        ──► config/config_manager.py
├── onvif_client.py ──► config/config_manager.py
├── ptz_controller.py ──► onvif_client.py
└── usb_camera.py ──► (no dependencies)
```
