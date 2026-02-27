# test_detection.py Design Document

## Overview
Tests for detection module.

## Test Cases

### MotionDetector Tests
- `test_motion_detection` - Detect motion in frame
- `test_no_motion` - No motion scenario
- `test_motion_regions` - Multiple motion regions

### FaceDetector Tests
- `test_face_detection` - Detect faces
- `test_no_face` - No face scenario
- `test_frontal_face` - Frontal face validation

### YOLODetector Tests
- `test_person_detection` - Detect persons
- `test_multiple_persons` - Multiple persons
- `test_empty_frame` - Empty frame handling

## Run Tests

```bash
pytest packages/tests/test_detection.py -v
```
