# Event Module Design Document

## Overview

The event module provides ONVIF event subscription and monitoring functionality.

## Files

| File | Purpose |
|------|---------|
| `event_monitor.py` | ONVIF event subscription and monitoring |

---

## event_monitor.py

### Purpose
Monitors ONVIF events from cameras for motion detection and other events.

### Classes

#### MotionEvent
Motion detection event.

**Fields:**
- `camera_id: str` - Camera identifier
- `timestamp: float` - Event timestamp
- `source: str` - Event source

#### EventMonitor
ONVIF event monitor for motion detection.

**Constructor Parameters:**
- `onvif_client: ONVIFClient` - ONVIF client
- `poll_interval: float = 1.0` - Polling interval (seconds)

**Methods:**
| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `start()` | - | `bool` | Start event monitoring |
| `stop()` | - | `None` | Stop event monitoring |
| `get_event()` | `timeout: float` | `MotionEvent` | Get event from queue |
| `set_callback()` | `callback: Callable` | `None` | Set event callback |

### Usage

```python
from packages.event.event_monitor import EventMonitor

def on_motion(event):
    print(f"Motion detected at {event.timestamp}")

monitor = EventMonitor(onvif_client)
monitor.set_callback(on_motion)
monitor.start()

# Or poll for events
event = monitor.get_event(timeout=5.0)
```

### Call Flow

```
CameraMonitor
    │
    ▼
EventMonitor(onvif_client)
    │
    ├──► ONVIFClient.subscribe_events()
    │         └──► WS-Event subscription
    │
    └──► Start monitor thread
              │
              ├──► Pull events from queue
              │
              └──► Call event_callback
```

### Event Types

- `motion_started` - Motion detected
- `motion_ended` - Motion stopped
- ` RelayTriggered` - External trigger

### Fallback

If ONVIF event subscription fails, uses polling mode with configured interval.
