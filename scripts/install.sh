#!/bin/bash

set -e

echo "========================================="
echo "HomeGuard Installation Script"
echo "========================================="

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "Project directory: $PROJECT_DIR"

echo ""
echo "Step 1: Installing system dependencies..."
echo ""

if command -v apt-get &> /dev/null; then
    sudo apt-get update
    sudo apt-get install -y \
        libavformat-dev \
        libavcodec-dev \
        libavdevice-dev \
        libavutil-dev \
        libswscale-dev \
        libswresample-dev \
        libjpeg-dev \
        libpng-dev \
        libopencv-dev \
        python3-dev \
        python3-pip \
        python3-venv \
        ffmpeg \
        libglib2.0-0
    sudo apt install libgl1 libglx-mesa0 libegl1
    sudo apt install \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1   
elif command -v yum &> /dev/null; then
    sudo yum install -y \
        opencv-devel \
        ffmpeg-devel \
        python3-devel \
        python3-pip
elif command -v pacman &> /dev/null; then
    sudo pacman -S --noconfirm \
        opencv \
        ffmpeg \
        python \
        python-pip
fi

echo ""
echo "Step 2: Creating virtual environment..."
echo ""

cd "$PROJECT_DIR"
python3 -m venv venv

echo ""
echo "Step 3: Activating virtual environment..."
echo ""

source venv/bin/activate

echo ""
echo "Step 4: Installing Python dependencies..."
echo ""

pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "Step 5: Creating required directories..."
echo ""

sudo mkdir -p /var/log/homeguard
sudo mkdir -p /var/lib/homeguard/recordings
sudo mkdir -p /var/lib/homeguard/faces
sudo mkdir -p /var/lib/homeguard/temp
sudo mkdir -p /tmp/homeguard

sudo chmod -R 777 /var/log/homeguard
sudo chmod -R 777 /var/lib/homeguard

echo ""
echo "Step 6: Creating sample configuration..."
echo ""

if [ ! -f "$PROJECT_DIR/config.yaml" ]; then
    python3 -c "from homeguard.config.config_manager import ConfigManager; ConfigManager.create_sample_config('$PROJECT_DIR/config.yaml')"
    echo "Sample configuration created at: $PROJECT_DIR/config.yaml"
fi

echo ""
echo "========================================="
echo "Installation Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Edit config.yaml with your camera settings"
echo "2. Run: source venv/bin/activate"
echo "3. Run: python main.py"
echo ""
echo "Or for testing:"
echo "  python main.py --create-config"
echo ""
