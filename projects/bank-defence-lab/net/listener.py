#!/usr/bin/env python3
"""A small program that answers on some ports, so that every test has a real partner: listener.py <name> <port> [<port> ...]
Port 80 speaks HTTP. Port 514 listens for UDP messages. Every other port says who it is and closes."""
import datetime
import socket
import socketserver
import sys
import threading

NAME = sys.argv[1]


def note(text):
    print(datetime.datetime.now().isoformat(timespec="milliseconds"), text, flush=True)


class Tcp(socketserver.BaseRequestHandler):
    def handle(self):
        port = self.server.server_address[1]
        self.request.settimeout(3)
        if port == 80:
            try: first = self.request.recv(4096).split(b"\r\n")[0].decode("latin-1")
            except OSError: first = ""
            body = f"<title>{NAME}.sitara.lab</title>\n<p>Hello from {NAME}. Invented bank, invented data.</p>\n"
            self.request.sendall(f"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n{body}".encode())
        else:
            first = "connected"
            self.request.sendall(f"{NAME} port {port}\n".encode())
        note(f"from={self.client_address[0]} port={port} {first}")


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def udp(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", port))
    while True:
        data, who = s.recvfrom(4096)
        note(f"from={who[0]} port={port}/udp {data.decode('utf-8', 'replace').strip()}")
        s.sendto(b"got it\n", who)


for p in map(int, sys.argv[2:]):
    if p == 514: threading.Thread(target=udp, args=(p,), daemon=True).start()
    else: threading.Thread(target=Server(("0.0.0.0", p), Tcp).serve_forever, daemon=True).start()
threading.Event().wait()
