"""Smart Doctor AI — entry point.

Usage:
    venv\\Scripts\\python run.py
Then open the printed URL in your browser. Works fully offline.
"""
import os
import socket
import sys

from app import create_app

# Windows consoles often default to cp1252, which cannot print Bangla
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HOST = "127.0.0.1"


def pick_port(preferred):
    """Use the preferred port, or the next free one if it's already taken."""
    for port in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((HOST, port))
                return port
            except OSError:
                continue
    return preferred  # let Flask raise a clear error


app = create_app()

if __name__ == "__main__":
    port = pick_port(int(os.environ.get("PORT", "5050")))
    print("=" * 56)
    print("  Smart Doctor AI — স্মার্ট ডাক্তার এআই")
    print(f"  Open:  http://{HOST}:{port}")
    print("  Stop:  Ctrl+C")
    print("=" * 56)
    app.run(host=HOST, port=port, debug=False)
