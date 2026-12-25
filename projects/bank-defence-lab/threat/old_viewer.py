#!/usr/bin/env python3
"""The forgotten service: a small web page that somebody started on the log server for a test and never stopped.
Planted by forgotten.py. Everything in it is invented, also the password."""
import http.server

PAGES = {
    "/": "<title>log viewer TEST</title>\n<p>Test version, March 2023. Settings: /settings.txt</p>\n",
    "/settings.txt": "# TODO remove after the test\npay_address = 10.66.30.10:8443\npay_user    = web-orders\npay_password = invented-Example-1\n",
}


class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGES.get(self.path)
        self.send_response(200 if body else 404)
        self.end_headers()
        self.wfile.write((body or "not found\n").encode())


http.server.ThreadingHTTPServer(("0.0.0.0", 80), Page).serve_forever()
