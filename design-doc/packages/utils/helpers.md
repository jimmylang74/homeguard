# helpers.py Design Document

## Overview
Helper utilities for common tasks.

## Functions

### ensure_directory

Ensure directory exists.

```python
def ensure_directory(path: str) -> Path
```

**Parameters:**
- `path` - Directory path

**Returns:** Path object

### generate_id

Generate unique ID.

```python
def generate_id() -> str
```

**Returns:** 8-character hex string

### format_timestamp

Format timestamp for filenames.

```python
def format_timestamp(timestamp: float = None) -> str
```

**Parameters:**
- `timestamp` - Unix timestamp (default: current time)

**Returns:** Formatted string (YYYYMMDD_HHMMSS)

### get_date_directory

Get date-based directory.

```python
def get_date_directory(base_dir: str) -> Path
```

**Parameters:**
- `base_dir` - Base directory path

**Returns:** Path to date directory (base_dir/YYYY-MM-DD)

### safe_filename

Sanitize filename.

```python
def safe_filename(filename: str) -> str
```

**Parameters:**
- `filename` - Original filename

**Returns:** Sanitized filename

### get_file_size_mb

Get file size in MB.

```python
def get_file_size_mb(filepath: str) -> float
```

**Parameters:**
- `filepath` - Path to file

**Returns:** File size in MB (0.0 if not found)

### dict_get

Safely get nested dictionary value.

```python
def dict_get(d: dict, key: str, default: Any = None) -> Any
```

**Parameters:**
- `d` - Dictionary
- `key` - Dot-separated key path (e.g., "a.b.c")
- `default` - Default value if not found

**Returns:** Value or default

### Usage

```python
from packages.utils.helpers import (
    ensure_directory,
    generate_id,
    format_timestamp,
    get_date_directory,
    safe_filename,
    get_file_size_mb,
    dict_get
)

# Create directory
path = ensure_directory("/tmp/myapp/data")

# Generate ID
id = generate_id()  # e.g., "a1b2c3d4"

# Format timestamp
ts = format_timestamp()  # e.g., "20240115_143022"

# Date directory
dir = get_date_directory("/var/data")  # e.g., "/var/data/2024-01-15"

# Safe filename
name = safe_filename("file<name>.txt")  # e.g., "file_name_.txt"

# File size
size = get_file_size_mb("/path/to/file.txt")

# Nested dict
value = dict_get(config, "camera.detection.confidence", 0.5)
```
