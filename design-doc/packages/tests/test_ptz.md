# test_ptz.py Design Document

## Overview
Tests for PTZ controller.

## Test Cases

### PTZController Tests
- `test_continuous_move` - Continuous pan/tilt/zoom
- `test_absolute_move` - Absolute position move
- `test_relative_move` - Relative position move
- `test_stop` - Stop movement

### TargetPosition Tests
- `test_target_tracking` - Target tracking
- `test_tracklet_creation` - Tracklet creation

## Run Tests

```bash
pytest packages/tests/test_ptz.py -v
```
