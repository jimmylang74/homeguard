# test_config.py Design Document

## Overview
Tests for config module.

## Test Cases

### ConfigManager Tests
- `test_load_config` - Load YAML config
- `test_default_config` - Default configuration
- `test_validate_config` - Config validation
- `test_missing_fields` - Missing field handling

### DataClass Tests
- `test_camera_config` - Camera configuration
- `test_detection_config` - Detection configuration
- `test_recording_config` - Recording configuration

## Run Tests

```bash
pytest packages/tests/test_config.py -v
```
