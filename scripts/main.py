
#!/usr/bin/env python3
"""
Feishu Send Voice Skill - Main Script
"""

import os
import sys
import json
import subprocess
import argparse
import tempfile
from pathlib import Path

# Try to import OpenClaw tts (optional)
try:
    from openclaw import tts
    HAS_TTS = True
except ImportError:
    HAS_TTS = False

import requests

def load_config():
    """Load configuration from file"""
    config_path = Path.home() / ".config" / "feishu-send-voice" / "config.json"
    
    if not config_path.exists():
        print(f"❌ Config file not found: {config_path}")
        print("Please create the config file first!")
        sys.exit(1)
    
    with open(config_path, "r") as f:
        return json.load(f)

def get_tenant_access_token(app_id, app_secret):
    """Get tenant access token from Feishu"""
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    
    payload = {
        "app_id": app_id,
        "app_secret": app_secret
    }
    
    response = requests.post(url, json=payload, timeout=30)
    
    if response.status_code == 200:
        result = response.json()
        if result.get("code") == 0:
            return result["tenant_access_token"]
        else:
            print(f"❌ Error getting token: {result.get('msg')}")
            sys.exit(1)
    else:
        print(f"❌ Error getting token: {response.status_code}")
        print(response.text)
        sys.exit(1)

def generate_tts_audio(text, output_dir=None):
    """Generate audio using OpenClaw TTS"""
    if not HAS_TTS:
        print("❌ OpenClaw TTS not available")
        sys.exit(1)
    
    print(f"🎤 Generating TTS audio for text: {text}")
    mp3_path = tts(text=text, channel="feishu")
    print(f"✅ TTS audio generated: {mp3_path}")
    return mp3_path

def convert_to_opus(input_path, output_path=None):
    """Convert audio to opus format using ffmpeg"""
    if output_path is None:
        output_path = input_path.replace(".mp3", ".opus").replace(".wav", ".opus")
    
    print(f"🎵 Converting to opus: {input_path} -> {output_path}")
    
    cmd = [
        "ffmpeg",
        "-y",
        "-i", input_path,
        "-c:a", "libopus",
        "-b:a", "32k",
        output_path
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"❌ Error converting audio: {result.stderr}")
        sys.exit(1)
    
    print(f"✅ Audio converted to opus: {output_path}")
    return output_path

def get_audio_duration(audio_path):
    """Get audio duration in seconds using ffprobe"""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio_path
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"⚠️  Could not get duration, using default 10s")
        return 10
    
    try:
        duration = float(result.stdout.strip())
        return int(duration)
    except (ValueError, IndexError):
        print(f"⚠️  Could not parse duration, using default 10s")
        return 10

def upload_to_feishu(opus_path, tenant_token):
    """Upload opus file to Feishu and get file_key"""
    url = "https://open.feishu.cn/open-apis/im/v1/files"
    
    duration = get_audio_duration(opus_path)
    file_name = Path(opus_path).name
    
    print(f"📤 Uploading to Feishu: {file_name} (duration: {duration}s)")
    
    headers = {
        "Authorization": f"Bearer {tenant_token}"
    }
    
    with open(opus_path, "rb") as f:
        files = {"file": (file_name, f, "audio/opus")}
        data = {
            "file_type": "opus",
            "file_name": file_name,
            "duration": duration
        }
        
        response = requests.post(url, headers=headers, files=files, data=data, timeout=60)
    
    if response.status_code == 200:
        result = response.json()
        if result.get("code") == 0:
            file_key = result["data"]["file_key"]
            print(f"✅ File uploaded, file_key: {file_key}")
            return file_key
        else:
            print(f"❌ Error uploading file: {result.get('msg')}")
            sys.exit(1)
    else:
        print(f"❌ Error uploading file: {response.status_code}")
        print(response.text)
        sys.exit(1)

def send_voice_message(file_key, receive_id, receive_id_type, tenant_token):
    """Send voice message via Feishu API"""
    url = "https://open.feishu.cn/open-apis/im/v1/messages"
    
    params = {
        "receive_id_type": receive_id_type
    }
    
    payload = {
        "receive_id": receive_id,
        "msg_type": "audio",
        "content": json.dumps({"file_key": file_key})
    }
    
    headers = {
        "Authorization": f"Bearer {tenant_token}",
        "Content-Type": "application/json"
    }
    
    print(f"📤 Sending voice message to: {receive_id} ({receive_id_type})")
    
    response = requests.post(url, params=params, json=payload, headers=headers, timeout=30)
    
    if response.status_code == 200:
        result = response.json()
        if result.get("code") == 0:
            message_id = result["data"]["message_id"]
            print(f"✅ Voice message sent successfully! message_id: {message_id}")
            return message_id
        else:
            print(f"❌ Error sending message: {result.get('msg')}")
            sys.exit(1)
    else:
        print(f"❌ Error sending message: {response.status_code}")
        print(response.text)
        sys.exit(1)

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Send voice messages to Feishu")
    parser.add_argument("--text", "-t", help="Text to convert to speech")
    parser.add_argument("--file", "-f", help="Existing audio file path")
    parser.add_argument("--receive-id", "-r", help="Receiver ID (open_id or chat_id)")
    parser.add_argument("--receive-id-type", "-rt", 
                        choices=["open_id", "chat_id"], 
                        help="Receiver ID type (open_id or chat_id)")
    
    args = parser.parse_args()
    
    # Validate arguments
    if not args.text and not args.file:
        print("❌ Either --text or --file is required")
        parser.print_help()
        sys.exit(1)
    
    if args.text and args.file:
        print("❌ Cannot use both --text and --file")
        parser.print_help()
        sys.exit(1)
    
    # Load config
    config = load_config()
    app_id = config["feishu"]["app_id"]
    app_secret = config["feishu"]["app_secret"]
    
    # Use default receive_id if not provided
    receive_id = args.receive_id or config["feishu"].get("default_receive_id")
    receive_id_type = args.receive_id_type or config["feishu"].get("default_receive_id_type", "open_id")
    
    if not receive_id:
        print("❌ receive_id is required (either via --receive-id or config)")
        sys.exit(1)
    
    print("="*60)
    print("Feishu Send Voice")
    print("="*60)
    
    # Step 1: Get tenant access token
    tenant_token = get_tenant_access_token(app_id, app_secret)
    
    # Step 2: Get audio file
    if args.text:
        mp3_path = generate_tts_audio(args.text)
    else:
        mp3_path = args.file
        print(f"📁 Using existing audio file: {mp3_path}")
    
    # Step 3: Convert to opus
    opus_path = convert_to_opus(mp3_path)
    
    # Step 4: Upload to Feishu
    file_key = upload_to_feishu(opus_path, tenant_token)
    
    # Step 5: Send voice message
    send_voice_message(file_key, receive_id, receive_id_type, tenant_token)
    
    print("\n" + "="*60)
    print("✅ All done!")
    print("="*60)

if __name__ == "__main__":
    main()

