# test_camera.py Design Document

## Overview
Tests for camera module.

## Test Cases

### CameraManager Tests
- `test_add_camera` - Add camera to manager
- `test_remove_camera` - Remove camera from manager
- `test_get_camera` - Get camera by ID
- `test_max_cameras` - Enforce max camera limit

### CameraConnection Tests
- `test_connect` - Connect to camera
- `test_disconnect` - Disconnect from camera
- `test_is_active` - Check active status

## Run Tests

```bash
pytest packages/tests/test_camera.py -v
```
