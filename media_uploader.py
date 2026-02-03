#!/usr/bin/env python3
"""
Helper script to upload local media files to a temporary hosting service
for use with Twilio WhatsApp API.

Note: This uses free hosting services for demonstration. For production,
consider using AWS S3, Twilio Assets, or your own hosting.
"""

import os
import sys
import requests
import base64
from urllib.parse import urlparse


def upload_to_fileio(filepath):
    """
    Upload file to file.io (temporary hosting, auto-deletes after download)
    Returns the public URL
    """
    if not os.path.exists(filepath):
        print(f"Error: File not found: {filepath}")
        return None

    try:
        with open(filepath, 'rb') as f:
            response = requests.post(
                'https://file.io',
                files={'file': f},
                timeout=30
            )

        if response.status_code == 200:
            data = response.json()
            return data.get('link')
        else:
            print(f"Upload failed: {response.status_code}")
            print(response.text)
            return None
    except Exception as e:
        print(f"Error uploading file: {e}")
        return None


def upload_to_catbox(filepath):
    """
    Upload file to catbox.moe (persistent hosting for images/videos)
    Returns the public URL
    """
    if not os.path.exists(filepath):
        print(f"Error: File not found: {filepath}")
        return None

    try:
        with open(filepath, 'rb') as f:
            response = requests.post(
                'https://litterbox.catbox.moe/resources/internals/api.php',
                data={'reqtype': 'fileupload', 'time': '1h'},
                files={'fileToUpload': f},
                timeout=30
            )

        if response.status_code == 200:
            return response.text.strip()
        else:
            print(f"Upload failed: {response.status_code}")
            print(response.text)
            return None
    except Exception as e:
        print(f"Error uploading file: {e}")
        return None


def get_public_url(filepath, service='catbox'):
    """
    Get a public URL for a local file

    Args:
        filepath: Path to local file
        service: 'catbox' (recommended for images/media) or 'fileio' (one-time use)

    Returns:
        Public URL string or None if failed
    """
    if service == 'catbox':
        return upload_to_catbox(filepath)
    elif service == 'fileio':
        return upload_to_fileio(filepath)
    else:
        print(f"Unknown service: {service}")
        return None


def main():
    if len(sys.argv) < 2:
        print("Usage: python media_uploader.py <filepath> [service]")
        print("Services: catbox (default), fileio")
        print("\nExample:")
        print("  python media_uploader.py photo.jpg")
        print("  python media_uploader.py document.pdf catbox")
        sys.exit(1)

    filepath = sys.argv[1]
    service = sys.argv[2] if len(sys.argv) > 2 else 'catbox'

    print(f"Uploading {filepath} to {service}...")
    url = get_public_url(filepath, service)

    if url:
        print(f"\nSuccess! Public URL:")
        print(url)
        print(f"\nYou can now paste this URL in the WhatsApp sender application.")
    else:
        print("\nUpload failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
