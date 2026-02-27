# test_integration.py Design Document

## Overview
Integration tests for the complete system.

## Test Cases

### Pipeline Integration
- `test_full_pipeline` - Complete detection pipeline
- `test_frame_processing` - Frame processing flow
- `test_tracking_integration` - Tracking integration

### End-to-End Tests
- `test_camera_to_output` - Camera to output flow
- `test_recording_workflow` - Recording workflow
- `test_face_capture_workflow` - Face capture workflow

## Run Tests

```bash
pytest packages/tests/test_integration.py -v
```
