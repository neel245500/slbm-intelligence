"""
Standalone Anti-Sleep / Keep-Alive Script for Render Free Tier.
Pings both the FastAPI Backend (/health) and Next.js Frontend every 10 minutes
to prevent Render from spinning down services after 15 minutes of inactivity.

Usage:
  python scripts/keep_alive.py
"""
import os
import time
import urllib.request
from datetime import datetime

BACKEND_URL = os.getenv("RENDER_BACKEND_URL", "https://slbm-intelligence-api.onrender.com")
FRONTEND_URL = os.getenv("RENDER_FRONTEND_URL", "https://slbm-intelligence-frontend.onrender.com")
INTERVAL_SECONDS = int(os.getenv("KEEP_ALIVE_INTERVAL", "600"))  # 10 minutes


def ping(url: str, label: str):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SLB-KeepAlive/1.0"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] {label} -> HTTP {resp.status}")
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {label} -> Error: {e}")


if __name__ == "__main__":
    print(f"Starting Render Keep-Alive every {INTERVAL_SECONDS}s...")
    print(f"  Backend:  {BACKEND_URL}/health")
    print(f"  Frontend: {FRONTEND_URL}")
    while True:
        ping(f"{BACKEND_URL}/health", "Backend")
        ping(FRONTEND_URL, "Frontend")
        time.sleep(INTERVAL_SECONDS)
