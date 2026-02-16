#!/usr/bin/env python3
"""
Simple HTTP Server for Resume Matcher Web Interface
Serves static files with proper MIME types
"""

import os
import http.server
import socketserver
import webbrowser
import threading
import time
from pathlib import Path

class StaticServer:
    def __init__(self, port=3000):
        self.port = port
        self.web_dir = Path(__file__).parent / "web"

    def start(self):
        """Start the static file server"""
        os.chdir(self.web_dir)

        handler = http.server.SimpleHTTPRequestHandler

        # Add proper MIME types
        handler.extensions_map.update({
            '.js': 'application/javascript',
            '.css': 'text/css',
            '.html': 'text/html',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.svg': 'image/svg+xml'
        })

        with socketserver.TCPServer(("", self.port), handler) as httpd:
            print(f"🌐 Serving Resume Matcher Web Interface")
            print(f"📍 URL: http://localhost:{self.port}")
            print(f"📁 Directory: {self.web_dir}")
            print(f"🚀 Opening browser...")
            print("-" * 50)

            # Open browser after a short delay
            def open_browser():
                time.sleep(1)
                webbrowser.open(f"http://localhost:{self.port}")

            threading.Thread(target=open_browser, daemon=True).start()

            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print("\n👋 Shutting down server...")
                httpd.shutdown()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Resume Matcher Web Interface Server")
    parser.add_argument("--port", type=int, default=3000, help="Port to serve on (default: 3000)")

    args = parser.parse_args()

    server = StaticServer(args.port)
    server.start()