#!/usr/bin/env python3
"""
QRbot Barcode Receiver Server
Dashboard: https://scan.slsby.com
Endpoint : https://scan.slsby.com/scan?token=<token>&user={nama}
HTTP Body: code={code}&format={format}
"""

import socket
from http.server import HTTPServer

from config import DB_PATH, BASE_URL
from database import init_db
from handler import Handler


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def main():
    init_db()
    port = 5000
    server = HTTPServer(("0.0.0.0", port), Handler)

    print("=" * 55)
    print("  QRbot Barcode Receiver Server")
    print("=" * 55)
    print(f"  Dashboard  : {BASE_URL}")
    print(f"  Endpoint   : {BASE_URL}/scan?token=&user={{nama}}")
    print(f"  HTTP Body  : code={{code}}&format={{format}}")
    print(f"  Database   : {DB_PATH}")
    print("=" * 55)
    print("  Tekan Ctrl+C untuk berhenti\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server dihentikan.")


if __name__ == "__main__":
    main()
