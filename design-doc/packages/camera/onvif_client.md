# onvif_client.py Design Document

## Overview
ONVIF protocol client for IP camera communication.

## Classes

### MediaProfile

ONVIF media profile.

**Fields:**
- `token: str` - Profile token
- `name: str` - Profile name
- `width: int` - Video width
- `height: int` - Video height
- `url: str` - Stream URL

### PTZCapabilities

PTZ capabilities of the camera.

**Fields:**
- `continuous_move: bool` - Supports continuous move
- `relative_move: bool` - Supports relative move
- `absolute_move: bool` - Supports absolute move

### ONVIFClient

ONVIF protocol client.

## Constructor
```python
ONVIFClient(config: CameraConfig)
```

## Methods

| Method | Return | Description |
|--------|--------|-------------|
| `connect()` | `bool` | Connect to camera |
| `get_profiles()` | `list[MediaProfile]` | Get media profiles |
| `get_stream_url()` | `str` | Get stream URL |
| `subscribe_events()` | `bool` | Subscribe to events |
| `get_snapshot()` | `np.ndarray` | Get snapshot |
| `get_capabilities()` | `dict` | Get capabilities |

### Usage

```python
from packages.camera.onvif_client import ONVIFClient

client = ONVIFClient(config)
client.connect()
profiles = client.get_profiles()
url = client.get_stream_url(profiles[0].token)
```
