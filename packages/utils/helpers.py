"""
Helper utilities for HomeGuard.
"""

import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


def ensure_directory(path: str) -> Path:
    """Ensure directory exists."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def generate_id() -> str:
    """Generate unique ID."""
    return uuid.uuid4().hex[:8]


def format_timestamp(timestamp: float = None) -> str:
    """Format timestamp for filenames."""
    if timestamp is None:
        timestamp = datetime.now().timestamp()
    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime("%Y%m%d_%H%M%S")


def get_date_directory(base_dir: str) -> Path:
    """Get date-based directory."""
    today = datetime.now().strftime("%Y-%m-%d")
    return ensure_directory(os.path.join(base_dir, today))


def safe_filename(filename: str) -> str:
    """Sanitize filename."""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename


def get_file_size_mb(filepath: str) -> float:
    """Get file size in MB."""
    try:
        return os.path.getsize(filepath) / (1024 * 1024)
    except OSError:
        return 0.0


def dict_get(d: dict, key: str, default: Any = None) -> Any:
    """Safely get nested dictionary value."""
    keys = key.split('.')
    value = d
    for k in keys:
        if isinstance(value, dict):
            value = value.get(k)
        else:
            return default
        if value is None:
            return default
    return value
