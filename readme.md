# This is the control script for the multiple GoPro Cameras.
# 終わり

# GoPro USB Control

Python script for controlling GoPro cameras via USB connection.

## Requirements
- Python 3.6+
- requests library
- GoPro Hero 5 or newer
- USB cable connection

## Installation
```bash
pip3 install requests
```

## Usage
```bash
# Auto-detect GoPro
./gopro_control.py status

# Start recording
./gopro_control.py start

# Record for 30 seconds
./gopro_control.py record 30

# Take photo
./gopro_control.py photo

# Set resolution
./gopro_control.py resolution 4k

# Set framerate
./gopro_control.py fps 60

# Timelapse (5 second interval, 20 photos)
./gopro_control.py timelapse 5 20

# Download last file
./gopro_control.py download
```# gopro-usb-control
