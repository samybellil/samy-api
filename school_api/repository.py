"""SQLite persistence for schools and students."""

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


class SchoolRepository:
    def __init__(self, path=None):
        self.path = Path(path or os.getenv("SCHOOL_DB_PATH", "school.db"))

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                yield db

    def initialize(self):
        with self.connection() as db:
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

    def create_school(self, name):
        with self.connection() as db:
            cursor = db.execute("INSERT INTO schools(name) VALUES (?)", (name,))
            return {"id": cursor.lastrowid, "name": name}

    def get_school(self, school_id):
        with self.connection() as db:
            row = db.execute("SELECT id, name FROM schools WHERE id = ?", (school_id,)).fetchone()
        return dict(row) if row else None

    def create_student(self, school_id, name, first_name, schedule):
        with self.connection() as db:
            cursor = db.execute(
                "INSERT INTO students(school_id, name, first_name, schedule) VALUES (?, ?, ?, ?)",
                (school_id, name, first_name, json.dumps(schedule, ensure_ascii=False)),
            )
            student_id = cursor.lastrowid
        return {
            "id": student_id,
            "school_id": school_id,
            "name": name,
            "first_name": first_name,
            "schedule": schedule,
        }

    def get_students(self, school_id):
        with self.connection() as db:
            rows = db.execute(
                "SELECT id, school_id, name, first_name, schedule "
                "FROM students WHERE school_id = ? ORDER BY id",
                (school_id,),
            ).fetchall()
        return [
            {**dict(row), "schedule": json.loads(row["schedule"])}
            for row in rows
        ]
