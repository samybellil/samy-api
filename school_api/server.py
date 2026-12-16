"""HTTP layer for the school REST API."""

import json
import re
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from .db import Repository
from .validation import DAYS, ValidationError, parse_student, required_text


class SchoolRequestHandler(BaseHTTPRequestHandler):
    repository = Repository()

    def do_POST(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path == "/school":
            self.create_school()
            return
        match = re.fullmatch(r"/school/(\d+)/student", path)
        if match:
            self.create_student(int(match.group(1)))
            return
        self.send_error_json(404, "Route not found")

    def do_GET(self):
        path = urlsplit(self.path).path.rstrip("/")
        school_match = re.fullmatch(r"/school/(\d+)", path)
        if school_match:
            school = self.repository.get_school(int(school_match.group(1)))
            if school is None:
                self.send_error_json(404, "School not found")
            else:
                self.send_json(200, school)
            return
        match = re.fullmatch(r"/school/(\d+)/(in|out)", path)
        if not match:
            self.send_error_json(404, "Route not found")
            return
        school_id, status = int(match.group(1)), match.group(2)
        if not self.repository.school_exists(school_id):
            self.send_error_json(404, "School not found")
            return
        now = datetime.now().astimezone()
        today = DAYS[now.weekday()]
        current_time = now.strftime("%H:%M")
        present, absent = [], []
        for student in self.repository.students_for_school(school_id):
            hours = student["schedule"][today]
            is_present = hours["arrival"] <= current_time < hours["departure"]
            (present if is_present else absent).append(student)
        students = present if status == "in" else absent
        self.send_json(200, {"school_id": school_id, "count": len(students), "students": students, "as_of": now.isoformat(timespec="seconds")})

    def create_school(self):
        payload = self.read_json()
        if payload is None:
            return
        try:
            name = required_text(payload.get("name") if isinstance(payload, dict) else None, "name")
        except ValidationError as exc:
            self.send_error_json(400, str(exc))
            return
        school = self.repository.create_school(name)
        self.send_json(201, school, {"Location": f"/school/{school['id']}"})

    def create_student(self, school_id):
        if not self.repository.school_exists(school_id):
            self.send_error_json(404, "School not found")
            return
        payload = self.read_json()
        if payload is None:
            return
        try:
            name, first_name, schedule = parse_student(payload)
        except ValidationError as exc:
            self.send_error_json(400, str(exc))
            return
        student = self.repository.create_student(school_id, name, first_name, schedule)
        self.send_json(201, student)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                raise ValidationError("Content-Length must be between 1 and 1000000 bytes")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if payload is None:
                raise ValidationError("The request body must be a JSON object")
            return payload
        except ValidationError as exc:
            self.send_error_json(400, str(exc))
            return None
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.send_error_json(400, "Request body must contain valid JSON")
            return None

    def send_json(self, status, payload, headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message):
        self.send_json(status, {"error": message})

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {self.address_string()} {fmt % args}")


def main():
    import os

    host = os.environ.get("SCHOOL_API_HOST", "127.0.0.1")
    port = int(os.environ.get("SCHOOL_API_PORT", "8000"))
    server = ThreadingHTTPServer((host, port), SchoolRequestHandler)
    print(f"School API listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping School API")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
