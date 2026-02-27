# Camera Module Design Document

## Overview

The camera module provides camera connection management, ONVIF protocol communication, and PTZ (Pan-Tilt-Zoom) control functionality.

## Files

| File | Purpose |
|------|---------|
| `camera_manager.py` | Camera connection lifecycle management |
| `onvif_client.py` | ONVIF protocol implementation |
| `ptz_controller.py` | PTZ camera control |

## Module Dependencies

```
camera/
├── camera_manager.py ──► onvif_client.py
│                        ──► ptz_controller.py
│                        ──► config/config_manager.py
├── onvif_client.py ──► config/config_manager.py
└── ptz_controller.py ──► onvif_client.py
```
