from __future__ import annotations

import json
import mimetypes
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from mercury_runtime import MercuryRuntime, RuntimeErrorPublic
from product_catalog import ProductCatalog
from product_repository import GCSProductRepository

ROOT = Path(__file__).resolve().parent


def create_catalog():
    return ProductCatalog(GCSProductRepository())


def create_runtime(contract):
    return MercuryRuntime(
        cartridge=contract,
        model=os.getenv("VERTEX_MODEL", "gemini-2.5-flash"),
        project=os.getenv("GOOGLE_CLOUD_PROJECT"),
        location=os.getenv("VERTEX_LOCATION", "us-central1"),
    )


class KokopelliHandler(BaseHTTPRequestHandler):
    server_version = "KokopelliEngine/1.0"

    @property
    def catalog(self):
        catalog = getattr(self.server, "product_catalog", None)
        return catalog if catalog is not None else create_catalog()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            return self.send_json({"status": "ok", "product": "Kokopelli Engine", "version": "1.0"})
        if path == "/api/products":
            try:
                return self.send_json({"products": self.catalog.public_products()})
            except RuntimeErrorPublic as exc:
                return self.send_json({"error": str(exc), "code": exc.code}, exc.status_code)
        if path == "/":
            return self.send_file(ROOT / "templates" / "index.html", "text/html; charset=utf-8")
        if path.startswith("/static/"):
            candidate = (ROOT / path.lstrip("/")).resolve()
            static_root = (ROOT / "static").resolve()
            if static_root not in candidate.parents:
                return self.send_error(HTTPStatus.NOT_FOUND)
            return self.send_file(candidate)
        return self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self):
        if urlparse(self.path).path != "/api/session":
            return self.send_error(HTTPStatus.NOT_FOUND)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 256 * 1024:
                raise RuntimeErrorPublic("A valid JSON request body is required.", "INVALID_REQUEST")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise RuntimeErrorPublic("A JSON object is required.", "INVALID_REQUEST")
            product_id = payload.pop("product_id", None)
            record = self.catalog.resolve(product_id)
            result = create_runtime(record.contract).respond(payload)
            result["product_id"] = record.product_id
            result["product_name"] = record.product_name
            result["product_version"] = record.version
            self.send_json(result)
        except RuntimeErrorPublic as exc:
            self.send_json({"error": str(exc), "code": exc.code}, exc.status_code)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json({"error": "A valid JSON request body is required.", "code": "INVALID_JSON"}, 400)
        except Exception:
            self.send_json({"error": "The product session could not be processed.", "code": "INTERNAL_ERROR"}, 500)

    def send_file(self, path: Path, content_type: str | None = None):
        if not path.is_file():
            return self.send_error(HTTPStatus.NOT_FOUND)
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.security_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.security_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def security_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")

    def log_message(self, format, *args):
        print(f"{self.address_string()} - {format % args}")


def create_server(host="0.0.0.0", port=None, product_catalog=None):
    resolved_port = int(os.getenv("PORT", "8080")) if port is None else int(port)
    server = ThreadingHTTPServer((host, resolved_port), KokopelliHandler)
    server.product_catalog = product_catalog
    return server


if __name__ == "__main__":
    server = create_server()
    print(f"Kokopelli Engine listening on port {server.server_port}")
    server.serve_forever()
