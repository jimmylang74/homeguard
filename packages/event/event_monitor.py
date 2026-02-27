"""
Event Monitor - monitors ONVIF events from cameras.
"""

import queue
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

from loguru import logger

from packages.camera.onvif_client import ONVIFClient


@dataclass
class MotionEvent:
    """Motion detection event."""
    camera_id: str
    timestamp: float
    source: str


class EventMonitor:
    """ONVIF event monitor for motion detection."""

    def __init__(self, onvif_client: ONVIFClient, poll_interval: float = 1.0):
        self.onvif_client = onvif_client
        self.poll_interval = poll_interval
        
        self.event_queue: queue.Queue[MotionEvent] = queue.Queue()
        self.is_running = False
        self.monitor_thread: Optional[threading.Thread] = None
        
        self.event_callback: Optional[Callable[[MotionEvent], None]] = None

    def start(self) -> bool:
        """Start event monitoring."""
        if self.is_running:
            return True
        
        logger.info("Starting event monitor")
        
        if self.onvif_client.config.onvif.event_subscription:
            success = self.onvif_client.subscribe_events(self._on_event)
            if success:
                logger.info("Event subscription successful")
            else:
                logger.warning("Event subscription failed, using polling fallback")
        
        self.is_running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        return True

    def stop(self) -> None:
        """Stop event monitoring."""
        self.is_running = False
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
            self.monitor_thread = None
        
        logger.info("Event monitor stopped")

    def _monitor_loop(self) -> None:
        """Main monitoring loop."""
        last_event_time = 0.0
        
        while self.is_running:
            current_time = time.time()
            
            if current_time - last_event_time >= self.poll_interval:
                event = self._poll_for_event()
                
                if event:
                    self.event_queue.put(event)
                    last_event_time = current_time
                    
                    if self.event_callback:
                        self.event_callback(event)
            
            time.sleep(0.1)

    def _poll_for_event(self) -> Optional[MotionEvent]:
        """Poll for motion events."""
        try:
            frame = self.onvif_client.get_snapshot()
            
            if frame is not None:
                return MotionEvent(
                    camera_id=self.onvif_client.config.id,
                    timestamp=time.time(),
                    source="poll"
                )
        except Exception as e:
            logger.debug(f"Poll check failed: {e}")
        
        return None

    def _on_event(self, event_data: str) -> None:
        """Handle incoming ONVIF event."""
        logger.info(f"Received event: {event_data}")
        
        event = MotionEvent(
            camera_id=self.onvif_client.config.id,
            timestamp=time.time(),
            source="onvif"
        )
        
        self.event_queue.put(event)
        
        if self.event_callback:
            self.event_callback(event)

    def get_event(self, timeout: float = 1.0) -> Optional[MotionEvent]:
        """Get next event from queue."""
        try:
            return self.event_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def set_callback(self, callback: Callable[[MotionEvent], None]) -> None:
        """Set event callback."""
        self.event_callback = callback

    def clear_queue(self) -> None:
        """Clear event queue."""
        while not self.event_queue.empty():
            try:
                self.event_queue.get_nowait()
            except queue.Empty:
                break
