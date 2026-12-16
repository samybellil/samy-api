"""HTTP adapter: routes requests and serializes responses."""

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .config import Settings
from .db import Repository
from .service import NotFoundError, SchoolService
from .validation import ValidationError

DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"
SCHOOL_ROUTE = re.compile(r"/school/(\d+)(?:/(student|in|out))?$")


class ApiHandler(BaseHTTPRequestHandler):
    """Keep HTTP concerns here; business rules live in SchoolService."""

    @property
    def service(self):
        return self.server.service

    def do_GET(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path == "/docs":
            return self.send_file(DOCS_DIR / "index.html", "text/html; charset=utf-8")
        if path == "/openapi.json":
            return self.send_file(DOCS_DIR / "openapi.json", "application/json; charset=utf-8")

        match = SCHOOL_ROUTE.fullmatch(path)
        if not match:
            return self.send_error_json(404, "Route not found")
        school_id = int(match.group(1))
        action = match.group(2)
        try:
            if action is None:
                result = self.service.get_school(school_id)
            elif action in ("in", "out"):
                result = self.service.attendance(school_id, action)
            else:
                return self.send_error_json(404, "Route not found")
        except NotFoundError as exc:
            return self.send_error_json(404, str(exc))
        self.send_json(200, result)

    def do_POST(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path == "/school":
            try:
                school = self.service.create_school(self.read_json())
            except ValidationError as exc:
                return self.send_error_json(400, str(exc))
            return self.send_json(201, school, {"Location": f"/school/{school['id']}"})

        match = SCHOOL_ROUTE.fullmatch(path)
        if match and match.group(2) == "student":
            try:
                student = self.service.create_student(int(match.group(1)), self.read_json())
            except ValidationError as exc:
                return self.send_error_json(400, str(exc))
            except NotFoundError as exc:
                return self.send_error_json(404, str(exc))
            return self.send_json(201, student)
        self.send_error_json(404, "Route not found")

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1_000_000:
                raise ValidationError("Content-Length must be between 1 and 1000000 bytes")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except ValidationError:
            raise
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValidationError("Request body must contain valid JSON") from exc
        if not isinstance(payload, dict):
            raise ValidationError("The request body must be a JSON object")
        return payload

    def send_json(self, status, payload, headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, content_type):
        try:
            body = path.read_bytes()
        except OSError:
            return self.send_error_json(500, "Documentation files are unavailable")
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message):
        self.send_json(status, {"error": message})

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {self.address_string()} {fmt % args}")


def create_server(settings=None):
    """Assemble the service, database repository and HTTP listener."""
    settings = settings or Settings.from_env()
    service = SchoolService(Repository(settings.database_path))
    server = ThreadingHTTPServer((settings.host, settings.port), ApiHandler)
    server.service = service
    return server


def main():
    server = create_server()
    host, port = server.server_address[:2]
    print(f"School API listening on http://{host}:{port}")
    print(f"Swagger UI: http://{host}:{port}/docs")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping School API")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
