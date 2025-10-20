#!/usr/bin/env python3
"""
GoPro USB Control Script
Uses HTTP over USB interface (GoPro acts as USB ethernet device)
Supports Hero 5 and newer models
"""

import requests
import json
import time
import argparse
import sys
import subprocess
from datetime import datetime
from pathlib import Path

class GoProUSB:
    def __init__(self, ip="172.2X.1YZ.51"):
        """
        Default GoPro USB IP varies by model:
        Hero 5-7: 10.5.5.9 (if in WiFi mode)
        Hero 8+: 172.20.110.51 (USB ethernet mode)
        Hero 9+: 172.2X.1YZ.51 where X,Y,Z vary
        """
        self.ip = ip
        self.base_url = f"http://{ip}:8080"
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'GoPro-USB-Control'})
        
    def detect_gopro(self):
        """Auto-detect GoPro USB IP"""
        possible_ips = [
            "172.20.110.51",
            "172.21.110.51", 
            "172.22.110.51",
            "172.23.110.51",
            "172.24.110.51",
            "172.25.110.51"
        ]
        
        print("Scanning for GoPro on USB...")
        for ip in possible_ips:
            self.ip = ip
            self.base_url = f"http://{ip}:8080"
            if self.get_status():
                print(f"GoPro found at {ip}")
                return True
        print("GoPro not detected")
        return False
    
    def get_status(self):
        """Get camera status"""
        url = f"{self.base_url}/gopro/camera/state"
        try:
            response = self.session.get(url, timeout=2)
            if response.status_code == 200:
                return response.json()
            return None
        except requests.RequestException:
            return None
    
    def get_media_list(self):
        """Get list of media files"""
        url = f"{self.base_url}/gopro/media/list"
        try:
            response = self.session.get(url, timeout=5)
            if response.status_code == 200:
                return response.json()
            return None
        except requests.RequestException as e:
            print(f"Media list failed: {e}")
            return None
    
    def start_recording(self):
        """Start video recording"""
        url = f"{self.base_url}/gopro/camera/shutter/start"
        try:
            response = self.session.get(url, timeout=5)
            if response.status_code == 200:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Recording STARTED")
                return True
            print(f"Failed: HTTP {response.status_code}")
            return False
        except requests.RequestException as e:
            print(f"Start recording failed: {e}")
            return False
    
    def stop_recording(self):
        """Stop video recording"""
        url = f"{self.base_url}/gopro/camera/shutter/stop"
        try:
            response = self.session.get(url, timeout=5)
            if response.status_code == 200:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Recording STOPPED")
                return True
            print(f"Failed: HTTP {response.status_code}")
            return False
        except requests.RequestException as e:
            print(f"Stop recording failed: {e}")
            return False
    
    def set_mode(self, mode):
        """Set camera mode"""
        modes = {
            "video": "Video",
            "photo": "Photo", 
            "timelapse": "TimeLapse"
        }
        
        if mode not in modes:
            print(f"Invalid mode. Options: {list(modes.keys())}")
            return False
        
        url = f"{self.base_url}/gopro/camera/presets/load?id={modes[mode]}"
        try:
            response = self.session.get(url, timeout=5)
            if response.status_code == 200:
                print(f"Mode set to: {mode}")
                return True
            return False
        except requests.RequestException as e:
            print(f"Set mode failed: {e}")
            return False
    
    def take_photo(self):
        """Capture photo"""
        self.set_mode("photo")
        time.sleep(0.5)
        
        url = f"{self.base_url}/gopro/camera/shutter/start"
        try:
            response = self.session.get(url, timeout=5)
            if response.status_code == 200:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Photo captured")
                return True
            return False
        except requests.RequestException as e:
            print(f"Photo capture failed: {e}")
            return False
    
    def set_resolution(self, resolution):
        """Set video resolution"""
        resolutions = {
            "1080": 9,
            "2.7k": 4,
            "4k": 1,
            "5.3k": 24
        }
        
        if resolution not in resolutions:
            print(f"Invalid resolution. Options: {list(resolutions.keys())}")
            return False
        
        url = f"{self.base_url}/gopro/camera/setting?setting=2&option={resolutions[resolution]}"
        try:
            response = self.session.get(url, timeout=5)
            if response.status_code == 200:
                print(f"Resolution set to: {resolution}")
                return True
            return False
        except requests.RequestException as e:
            print(f"Set resolution failed: {e}")
            return False
    
    def set_fps(self, fps):
        """Set video framerate"""
        framerates = {
            "24": 10,
            "30": 8,
            "60": 5,
            "120": 2,
            "240": 0
        }
        
        if str(fps) not in framerates:
            print(f"Invalid FPS. Options: {list(framerates.keys())}")
            return False
        
        url = f"{self.base_url}/gopro/camera/setting?setting=3&option={framerates[str(fps)]}"
        try:
            response = self.session.get(url, timeout=5)
            if response.status_code == 200:
                print(f"FPS set to: {fps}")
                return True
            return False
        except requests.RequestException as e:
            print(f"Set FPS failed: {e}")
            return False
    
    def download_last_media(self, output_dir="./downloads"):
        """Download most recent media file"""
        media = self.get_media_list()
        if not media or 'media' not in media:
            print("No media found")
            return False
        
        # Get last file
        last_dir = media['media'][-1]
        last_file = last_dir['fs'][-1]
        filename = last_file['n']
        
        url = f"{self.base_url}/videos/DCIM/{last_dir['d']}/{filename}"
        
        Path(output_dir).mkdir(exist_ok=True)
        output_path = Path(output_dir) / filename
        
        print(f"Downloading {filename}...")
        try:
            response = self.session.get(url, stream=True, timeout=30)
            total_size = int(response.headers.get('content-length', 0))
            
            with open(output_path, 'wb') as f:
                downloaded = 0
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        percent = (downloaded / total_size) * 100
                        print(f"\rProgress: {percent:.1f}%", end='')
            
            print(f"\nSaved to: {output_path}")
            return True
            
        except requests.RequestException as e:
            print(f"Download failed: {e}")
            return False
    
    def timed_recording(self, duration_sec):
        """Record for specified duration"""
        print(f"Recording for {duration_sec} seconds...")
        self.set_mode("video")
        time.sleep(1)
        
        if not self.start_recording():
            return False
        
        time.sleep(duration_sec)
        
        return self.stop_recording()
    
    def timelapse(self, interval_sec, count):
        """Capture timelapse sequence"""
        print(f"Timelapse: {count} photos at {interval_sec}s intervals")
        self.set_mode("photo")
        time.sleep(1)
        
        for i in range(count):
            print(f"Capture {i+1}/{count}")
            self.take_photo()
            if i < count - 1:
                time.sleep(interval_sec)
        
        print("Timelapse complete")
        return True
    
    def keep_alive(self):
        """Prevent auto-shutdown"""
        url = f"{self.base_url}/gopro/camera/keep_alive"
        try:
            self.session.get(url, timeout=2)
        except:
            pass

def main():
    parser = argparse.ArgumentParser(description='GoPro USB Control')
    parser.add_argument('--ip', default=None, help='GoPro IP (auto-detect if not specified)')
    parser.add_argument('--detect', action='store_true', help='Detect GoPro IP')
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Commands
    subparsers.add_parser('status', help='Get camera status')
    subparsers.add_parser('start', help='Start recording')
    subparsers.add_parser('stop', help='Stop recording')
    subparsers.add_parser('photo', help='Take photo')
    
    record_parser = subparsers.add_parser('record', help='Timed recording')
    record_parser.add_argument('duration', type=int, help='Duration in seconds')
    
    mode_parser = subparsers.add_parser('mode', help='Set mode')
    mode_parser.add_argument('mode', choices=['video', 'photo', 'timelapse'])
    
    res_parser = subparsers.add_parser('resolution', help='Set resolution')
    res_parser.add_argument('res', choices=['1080', '2.7k', '4k', '5.3k'])
    
    fps_parser = subparsers.add_parser('fps', help='Set framerate')
    fps_parser.add_argument('fps', type=int, choices=[24, 30, 60, 120, 240])
    
    subparsers.add_parser('download', help='Download last media file')
    
    timelapse_parser = subparsers.add_parser('timelapse', help='Timelapse capture')
    timelapse_parser.add_argument('interval', type=int, help='Interval in seconds')
    timelapse_parser.add_argument('count', type=int, help='Number of photos')
    
    subparsers.add_parser('list', help='List media files')
    
    args = parser.parse_args()
    
    # Initialize
    if args.ip:
        gopro = GoProUSB(args.ip)
    else:
        gopro = GoProUSB()
        if not gopro.detect_gopro():
            print("Failed to detect GoPro. Specify IP with --ip")
            sys.exit(1)
    
    # Execute command
    if args.command == 'status':
        status = gopro.get_status()
        if status:
            print(json.dumps(status, indent=2))
        else:
            print("Failed to get status")
    
    elif args.command == 'start':
        gopro.start_recording()
    
    elif args.command == 'stop':
        gopro.stop_recording()
    
    elif args.command == 'photo':
        gopro.take_photo()
    
    elif args.command == 'record':
        gopro.timed_recording(args.duration)
    
    elif args.command == 'mode':
        gopro.set_mode(args.mode)
    
    elif args.command == 'resolution':
        gopro.set_resolution(args.res)
    
    elif args.command == 'fps':
        gopro.set_fps(args.fps)
    
    elif args.command == 'download':
        gopro.download_last_media()
    
    elif args.command == 'timelapse':
        gopro.timelapse(args.interval, args.count)
    
    elif args.command == 'list':
        media = gopro.get_media_list()
        if media:
            print(json.dumps(media, indent=2))
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()