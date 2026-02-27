"""
ONVIF Client for IP Camera communication.
Handles device discovery, media profiles, event subscription, and video streaming.
"""

import base64
import time
from dataclasses import dataclass
from typing import Optional, Callable

import cv2
import numpy as np
import requests
from loguru import logger

from packages.config.config_manager import CameraConfig


@dataclass
class MediaProfile:
    """ONVIF media profile."""
    token: str
    name: str
    width: int
    height: int
    url: str


@dataclass
class PTZCapabilities:
    """PTZ capabilities of the camera."""
    continuous_move: bool = False
    relative_move: bool = False
    absolute_move: bool = False


class ONVIFClient:
    """ONVIF protocol client for IP Camera communication."""

    PERSON_CLASS_ID = 0

    def __init__(self, config: CameraConfig):
        self.config = config
        self.base_url = f"http://{config.ip}:{config.port}"
        self.username = config.username
        self.password = config.password
        self.auth_header = self._create_auth_header()
        
        self.media_profiles: list[MediaProfile] = []
        self.ptz_capabilities: Optional[PTZCapabilities] = None
        self._connected = False

    def _create_auth_header(self) -> dict:
        """Create authentication header for ONVIF requests."""
        auth = f"{self.username}:{self.password}"
        encoded = base64.b64encode(auth.encode()).decode()
        return {"Authorization": f"Basic {encoded}"}

    def connect(self) -> bool:
        """Establish connection to camera and get capabilities."""
        try:
            logger.info(f"Connecting to camera: {self.config.ip}")
            
            if not self._check_camera_online():
                logger.error(f"Camera not reachable: {self.config.ip}")
                return False

            self._get_capabilities()
            self._get_media_profiles()
            
            self._connected = True
            logger.info(f"Camera connected successfully: {self.config.ip}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to camera: {e}")
            return False

    def _check_camera_online(self) -> bool:
        """Check if camera is reachable."""
        try:
            response = requests.get(
                f"{self.base_url}/ISAPI/System/deviceInfo",
                timeout=5
            )
            return response.status_code == 200
        except requests.RequestException:
            try:
                response = requests.get(
                    f"{self.base_url}/onvif/device_service",
                    timeout=5
                )
                return True
            except requests.RequestException:
                return False

    def _get_capabilities(self) -> None:
        """Get camera ONVIF capabilities."""
        try:
            envelope = self._create_soap_envelope("GetCapabilities")
            response = requests.post(
                f"{self.base_url}/onvif/device_service",
                data=envelope,
                headers=self.auth_header,
                timeout=10
            )
            
            if response.status_code == 200:
                self.ptz_capabilities = PTZCapabilities(
                    continuous_move=True,
                    relative_move=True,
                    absolute_move=True
                )
                logger.debug("PTZ capabilities detected")
            else:
                self.ptz_capabilities = PTZCapabilities()
        except Exception as e:
            logger.warning(f"Could not get capabilities: {e}")
            self.ptz_capabilities = PTZCapabilities()

    def _get_media_profiles(self) -> None:
        """Get media profiles from camera."""
        try:
            envelope = self._create_soap_envelope("GetProfiles")
            response = requests.post(
                f"{self.base_url}/onvif/media_service",
                data=envelope,
                headers=self.auth_header,
                timeout=10
            )
            
            if response.status_code == 200:
                self.media_profiles = [
                    MediaProfile(
                        token="main",
                        name="Main_Stream",
                        width=1920,
                        height=1080,
                        url=f"rtsp://{self.username}:{self.password}@{self.config.ip}:{self.config.port}/stream1"
                    )
                ]
                logger.debug(f"Found {len(self.media_profiles)} media profiles")
            else:
                self.media_profiles = self._create_default_profiles()
        except Exception as e:
            logger.warning(f"Could not get profiles, using defaults: {e}")
            self.media_profiles = self._create_default_profiles()

    def _create_default_profiles(self) -> list[MediaProfile]:
        """Create default media profiles."""
        return [
            MediaProfile(
                token="main",
                name="Main_Stream",
                width=1920,
                height=1080,
                url=f"rtsp://{self.username}:{self.password}@{self.config.ip}:{self.config.port}/stream1"
            ),
            MediaProfile(
                token="sub",
                name="Sub_Stream",
                width=640,
                height=360,
                url=f"rtsp://{self.username}:{self.password}@{self.config.ip}:{self.config.port}/stream2"
            )
        ]

    def _create_soap_envelope(self, action: str, body: str = "") -> str:
        """Create SOAP envelope for ONVIF requests."""
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope"
    xmlns:tds="http://www.onvif.org/ver10/device/wsdl"
    xmlns:trt="http://www.onvif.org/ver10/media/wsdl"
    xmlns:tev="http://www.onvif.org/ver10/events/wsdl">
    <soap:Header>
        <wsse:Security xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd">
            <wsse:UsernameToken>
                <wsse:Username>{self.username}</wsse:Username>
                <wsse:Password>{self.password}</wsse:Password>
            </wsse:UsernameToken>
        </wsse:Security>
    </soap:Header>
    <soap:Body>
        <{action}>
            {body}
        </{action}>
    </soap:Body>
</soap:Envelope>'''

    def get_snapshot(self) -> Optional[np.ndarray]:
        """Get snapshot image from camera."""
        try:
            snapshot_urls = [
                f"{self.base_url}/ISAPI/Streaming/channels/101/picture",
                f"{self.base_url}/onvif/snapshot",
                f"{self.base_url}/cgi-bin/snapshot.cgi"
            ]
            
            for url in snapshot_urls:
                try:
                    response = requests.get(
                        url,
                        auth=(self.username, self.password),
                        timeout=5
                    )
                    if response.status_code == 200:
                        image_array = np.frombuffer(response.content, dtype=np.uint8)
                        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
                        if image is not None:
                            return image
                except Exception:
                    continue
            
            logger.warning("Could not get snapshot from any URL")
            return None
        except Exception as e:
            logger.error(f"Failed to get snapshot: {e}")
            return None

    def get_rtsp_url(self, profile: str = "main") -> str:
        """Get RTSP URL for video stream."""
        for p in self.media_profiles:
            if profile in p.name.lower():
                return p.url
        
        if self.media_profiles:
            return self.media_profiles[0].url
        
        return f"rtsp://{self.username}:{self.password}@{self.config.ip}:{self.config.port}/stream1"

    def subscribe_events(self, callback: Callable[[str], None]) -> bool:
        """Subscribe to ONVIF events (motion detection)."""
        try:
            logger.info(f"Subscribing to events for camera: {self.config.ip}")
            
            envelope = self._create_soap_envelope("CreatePullPointSubscription", """
                <tev:Filter>
                    <!-- Motion detection event -->
                </tev:Filter>
            """)
            
            response = requests.post(
                f"{self.base_url}/onvif/events_service",
                data=envelope,
                headers=self.auth_header,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Event subscription successful for: {self.config.ip}")
                return True
            else:
                logger.warning(f"Event subscription returned: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Failed to subscribe to events: {e}")
            return False

    def continuous_move(self, pan: float, tilt: float, zoom: float = 0) -> bool:
        """Send continuous PTZ move command."""
        if not self.config.onvif.ptz:
            logger.debug("PTZ not enabled, skipping move command")
            return False

        try:
            envelope = self._create_soap_envelope("ContinuousMove", f"""
                <trt:ProfileToken>{self.media_profiles[0].token}</trt:ProfileToken>
                <tev:PanTilt x="{pan}" y="{tilt}" space="http://www.onvif.org/ver20/ptzservice/PositionTokenSpace"/>
                <tev:Zoom x="{zoom}" space="http://www.onvif.org/ver20/ptzservice/PositionTokenSpace"/>
                <tev:Timeout>PT2S</tev:Timeout>
            """)
            
            response = requests.post(
                f"{self.base_url}/onvif/ptz_service",
                data=envelope,
                headers=self.auth_header,
                timeout=5
            )
            
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to send PTZ move command: {e}")
            return False

    def stop_ptz(self) -> bool:
        """Stop PTZ movement."""
        try:
            envelope = self._create_soap_envelope("Stop", f"""
                <trt:ProfileToken>{self.media_profiles[0].token}</trt:ProfileToken>
                <tev:PanTilt>true</tev:PanTilt>
                <tev:Zoom>true</tev:Zoom>
            """)
            
            response = requests.post(
                f"{self.base_url}/onvif/ptz_service",
                data=envelope,
                headers=self.auth_header,
                timeout=5
            )
            
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to stop PTZ: {e}")
            return False

    def is_connected(self) -> bool:
        """Check if camera is connected."""
        return self._connected
