#!/usr/bin/env python3
"""
Simple HTTP server for the Gaussian Splat Viewer.
Serves the viewer on http://localhost:8080
"""
import http.server
import socketserver
import os
import sys
from pathlib import Path

PORT = 8080

class CORSRequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP request handler with CORS support for ES modules."""

    def end_headers(self):
        # Add CORS headers
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')

        # Set correct MIME types for JavaScript modules
        if self.path.endswith('.js'):
            self.send_header('Content-Type', 'application/javascript')
        elif self.path.endswith('.ply'):
            self.send_header('Content-Type', 'application/octet-stream')

        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()


def main():
    # Change to the project root directory (parent of viewer/)
    viewer_dir = Path(__file__).parent
    project_root = viewer_dir.parent
    os.chdir(project_root)

    print(f"\n{'='*60}")
    print(f"  Gaussian Splat Viewer Server")
    print(f"{'='*60}\n")
    print(f"  Server starting at: http://localhost:{PORT}/viewer/")
    print(f"  Serving from: {project_root}\n")
    print(f"  Available files:")
    print(f"    - chair_result.ply")
    print(f"    - test_chair.png")
    print(f"    - test_chair_mask.png\n")
    print(f"  Press Ctrl+C to stop the server")
    print(f"{'='*60}\n")

    try:
        with socketserver.TCPServer(("", PORT), CORSRequestHandler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\nServer stopped.")
        sys.exit(0)


if __name__ == '__main__':
    main()
