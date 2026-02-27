#!/bin/bash

echo "Testing camera connection..."
echo ""

if [ -z "$1" ]; then
    echo "Usage: $0 <camera_ip> [username] [password]"
    echo ""
    echo "Example:"
    echo "  $0 192.168.1.100 admin admin123"
    exit 1
fi

CAMERA_IP=$1
USERNAME=${2:-admin}
PASSWORD=${3:-admin123}

echo "Testing connection to $CAMERA_IP"
echo "Username: $USERNAME"
echo ""

VENV_PATH="$(dirname "$0")/../venv"

if [ -d "$VENV_PATH" ]; then
    source "$VENV_PATH/bin/activate"
fi

python3 << EOF
import sys
import requests

camera_ip = "$CAMERA_IP"
username = "$USERNAME"
password = "$PASSWORD"

print(f"Testing HTTP connection to {camera_ip}...")

try:
    response = requests.get(
        f"http://{camera_ip}/ISAPI/System/deviceInfo",
        auth=(username, password),
        timeout=5
    )
    print(f"HTTP Response: {response.status_code}")
except Exception as e:
    print(f"HTTP connection failed: {e}")

print("")
print("Testing ONVIF connection...")

try:
    import xml.etree.ElementTree as ET
    
    soap_envelope = '''<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope">
    <soap:Body>
        <GetDeviceInformation xmlns="http://www.onvif.org/ver10/device/wsdl"/>
    </soap:Body>
</soap:Envelope>'''
    
    response = requests.post(
        f"http://{camera_ip}/onvif/device_service",
        data=soap_envelope,
        headers={"Content-Type": "application/soap+xml"},
        auth=(username, password),
        timeout=5
    )
    print(f"ONVIF Response: {response.status_code}")
    
    if response.status_code == 200:
        print("ONVIF connection successful!")
except Exception as e:
    print(f"ONVIF connection failed: {e}")

print("")
print("Testing RTSP stream...")

try:
    import cv2
    
    rtsp_url = f"rtsp://{username}:{password}@{camera_ip}:554/stream1"
    cap = cv2.VideoCapture(rtsp_url)
    
    if cap.isOpened():
        ret, frame = cap.read()
        if ret:
            print("RTSP stream: OK")
        else:
            print("RTSP stream: Could not read frame")
        cap.release()
    else:
        print("RTSP stream: Failed to open")
except Exception as e:
    print(f"RTSP stream failed: {e}")

print("")
print("Test complete!")
EOF
