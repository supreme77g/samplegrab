#!/bin/sh
cd "$(dirname "$0")"
python3 -m pip install -U --quiet yt-dlp 2>/dev/null || python3 -m pip install -U --quiet --break-system-packages yt-dlp
python3 server.py
