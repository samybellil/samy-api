"""School attendance REST API. Run with: python app.py"""

import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).parent
DATABASE = Path(os.getenv("SCHOOL_DB_PATH", "school.db"))
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
FRENCH_DAYS = dict(zip(("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"), DAYS))


class BadRequest(ValueError):
    pass


def connect():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize_database():
    with closing(connect()) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS schools (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                school_id INTEGER NOT NULL REFERENCES schools(id),
                name TEXT NOT NULL,
                first_name TEXT NOT NULL,
                schedule TEXT NOT NULL
            );
        """)


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise BadRequest(f"'{field}' must be a non-empty string")
    return value.strip()


def parse_student(data):
    name = required_text(data.get("name"), "name")
    first_name = required_text(data.get("first_name"), "first_name")
    entries = data.get("schedule")
    if not isinstance(entries, list) or len(entries) != 7:
        raise BadRequest("'schedule' must contain exactly 7 day entries")

    schedule = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("day"), str):
            raise BadRequest("Each schedule entry needs a day, arrival and departure")
        raw_day = entry["day"].strip().lower()
        day = FRENCH_DAYS.get(raw_day, raw_day)
        if day not in DAYS or day in schedule:
            raise BadRequest(f"Invalid or duplicate day: {raw_day}")
        try:
            arrival = time.fromisoformat(entry["arrival"])
            departure = time.fromisoformat(entry["departure"])
        except (KeyError, TypeError, ValueError) as exc:
            raise BadRequest("Arrival and departure must use HH:MM") from exc
        if len(entry["arrival"]) != 5 or len(entry["departure"]) != 5 or departure <= arrival:
            raise BadRequest("Use HH:MM times and make departure later than arrival")
        schedule[day] = {"arrival": arrival.strftime("%H:%M"), "departure": departure.strftime("%H:%M")}
    if set(schedule) != set(DAYS):
        raise BadRequest("Provide each day of the week exactly once")
    return name, first_name, schedule


def school_exists(school_id):
    with closing(connect()) as db:
        return db.execute("SELECT 1 FROM schools WHERE id = ?", (school_id,)).fetchone() is not None


def students_for_school(school_id):
    with closing(connect()) as db:
        rows = db.execute(
            "SELECT id, name, first_name, schedule FROM students WHERE school_id = ? ORDER BY id",
            (school_id,),
        ).fetchall()
    return [
        {"id": row["id"], "name": row["name"], "first_name": row["first_name"], "schedule": json.loads(row["schedule"])}
        for row in rows
    ]


class ApiHandler(BaseHTTPRequestHandler):
    def send_json(self, status, data, headers=None):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message):
        self.send_json(status, {"error": message})

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1_000_000:
                raise BadRequest("Request body is empty or too large")
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except BadRequest:
            raise
        except (ValueError, UnicodeDecodeError) as exc:
            raise BadRequest("Request body must be valid JSON") from exc
        if not isinstance(data, dict):
            raise BadRequest("Request body must be a JSON object")
        return data

    def do_GET(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path in ("/docs", "/openapi.json"):
            file = ROOT / "docs" / ("index.html" if path == "/docs" else "openapi.json")
            content_type = "text/html; charset=utf-8" if path == "/docs" else "application/json; charset=utf-8"
            body = file.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        parts = path.strip("/").split("/")
        if len(parts) == 2 and parts[0] == "school" and parts[1].isdigit():
            school_id = int(parts[1])
            with closing(connect()) as db:
                row = db.execute("SELECT id, name FROM schools WHERE id = ?", (school_id,)).fetchone()
            if row is None:
                return self.send_error_json(404, "School not found")
            return self.send_json(200, dict(row))

        if len(parts) == 3 and parts[0] == "school" and parts[1].isdigit() and parts[2] in ("in", "out"):
            school_id, status = int(parts[1]), parts[2]
            if not school_exists(school_id):
                return self.send_error_json(404, "School not found")
            now = datetime.now().astimezone()
            day, current_time = DAYS[now.weekday()], now.strftime("%H:%M")
            students = students_for_school(school_id)
            students = [student for student in students if
                        (student["schedule"][day]["arrival"] <= current_time < student["schedule"][day]["departure"])
                        == (status == "in")]
            return self.send_json(200, {
                "school_id": school_id,
                "count": len(students),
                "students": students,
                "as_of": now.isoformat(timespec="seconds"),
            })
        self.send_error_json(404, "Route not found")

    def do_POST(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        try:
            data = self.read_json()
            if path == "/school":
                name = required_text(data.get("name"), "name")
                with closing(connect()) as db, db:
                    cursor = db.execute("INSERT INTO schools(name) VALUES (?)", (name,))
                return self.send_json(201, {"id": cursor.lastrowid, "name": name},
                                      {"Location": f"/school/{cursor.lastrowid}"})

            match = re.fullmatch(r"/school/(\d+)/student", path)
            if match:
                school_id = int(match.group(1))
                if not school_exists(school_id):
                    return self.send_error_json(404, "School not found")
                name, first_name, schedule = parse_student(data)
                with closing(connect()) as db, db:
                    cursor = db.execute(
                        "INSERT INTO students(school_id, name, first_name, schedule) VALUES (?, ?, ?, ?)",
                        (school_id, name, first_name, json.dumps(schedule, ensure_ascii=False)),
                    )
                return self.send_json(201, {
                    "id": cursor.lastrowid, "school_id": school_id, "name": name,
                    "first_name": first_name, "schedule": schedule,
                })
            self.send_error_json(404, "Route not found")
        except BadRequest as exc:
            self.send_error_json(400, str(exc))


def main():
    global DATABASE
    DATABASE = Path(os.getenv("SCHOOL_DB_PATH", "school.db"))
    initialize_database()
    host = os.getenv("SCHOOL_API_HOST", "127.0.0.1")
    port = int(os.getenv("SCHOOL_API_PORT", "8000"))
    server = ThreadingHTTPServer((host, port), ApiHandler)
    print(f"API: http://{host}:{port} | Swagger: http://{host}:{port}/docs")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
