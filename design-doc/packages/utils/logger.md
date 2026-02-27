# logger.py Design Document

## Overview
Logger configuration using Loguru.

## Function: setup_logger

Setup application logger.

### Signature
```python
setup_logger(log_level: str = "INFO", log_file: str = None) -> None
```

**Parameters:**
- `log_level` - Log level (DEBUG, INFO, WARNING, ERROR)
- `log_file` - Optional log file path

### Features

1. **Console Output**: Colored output to stderr
2. **File Output**: Optional file logging with rotation
3. **Rotation**: 100 MB per file
4. **Retention**: 30 days
5. **Compression**: ZIP compression for old files

### Log Format

**Console:**
```
2024-01-15 14:30:22 | INFO     | module:function:line - Message
```

**File:**
```
2024-01-15 14:30:22 | INFO     | module:function:line - Message
```

### Usage

```python
from packages.utils.logger import setup_logger, get_logger

# Setup logger
setup_logger(log_level="DEBUG", log_file="/var/log/homeguard/homeguard.log")

# Get logger instance
logger = get_logger()
logger.info("Application started")
logger.error("Something went wrong")
```

### Log Levels

| Level | Description |
|-------|-------------|
| DEBUG | Detailed information for debugging |
| INFO | General information |
| WARNING | Warning messages |
| ERROR | Error messages |
