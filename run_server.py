"""
run_server.py

Launch the CFSS Beam-Column web application.
Usage:
    python run_server.py              # starts on http://localhost:8000
    python run_server.py --port 5000  # custom port
"""

import argparse
import os
import sys
import webbrowser
import threading

# Ensure project root is on sys.path
_root = os.path.abspath(os.path.dirname(__file__))
if _root not in sys.path:
    sys.path.insert(0, _root)

import uvicorn


def main():
    parser = argparse.ArgumentParser(description="CFSS Beam-Column Web Server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address")
    parser.add_argument("--port", type=int, default=8000, help="Port number")
    parser.add_argument("--no-browser", action="store_true", help="Don't auto-open browser")
    args = parser.parse_args()

    if not args.no_browser:
        url = f"http://{args.host}:{args.port}"
        threading.Timer(1.5, webbrowser.open, args=(url,)).start()
        print(f"\n  🌐 Opening {url} in your browser...\n")

    uvicorn.run(
        "web.app:app",
        host=args.host,
        port=args.port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
