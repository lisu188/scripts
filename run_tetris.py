#!/usr/bin/env python3
"""Run a simple HTTP server and open the Tetris game in a browser."""
import http.server
import os
import socketserver
import threading
import webbrowser

PORT = 8000


def main():
    os.chdir(os.path.dirname(__file__))
    handler = http.server.SimpleHTTPRequestHandler
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)

    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://localhost:{PORT}/tetris.html"
    print(f"Serving {url}")
    webbrowser.open(url)
    try:
        input("Press Enter to stop the server...\n")
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
