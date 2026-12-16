"""SQLite persistence for schools, students and weekly schedules."""

import json
import os
import sqlite3
from pathlib import Path


DEFAULT_DB = Path(os.environ.get("SCHOOL_DB_PATH", "school.db"))


class Repository:
    def __init__(self, path=DEFAULT_DB):
        self.path = str(path)
        self.initialize()

    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self):
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS schools (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    school_id INTEGER NOT NULL REFERENCES schools(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    first_name TEXT NOT NULL,
                    schedule TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS students_school_id_idx ON students(school_id);
                """
            )

    def create_school(self, name):
        with self.connect() as connection:
            cursor = connection.execute("INSERT INTO schools(name) VALUES (?)", (name,))
            return {"id": cursor.lastrowid, "name": name}

    def school_exists(self, school_id):
        with self.connect() as connection:
            return connection.execute("SELECT 1 FROM schools WHERE id = ?", (school_id,)).fetchone() is not None

    def get_school(self, school_id):
        with self.connect() as connection:
            row = connection.execute("SELECT id, name FROM schools WHERE id = ?", (school_id,)).fetchone()
        return dict(row) if row else None

    def create_student(self, school_id, name, first_name, schedule):
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO students(school_id, name, first_name, schedule) VALUES (?, ?, ?, ?)",
                (school_id, name, first_name, json.dumps(schedule)),
            )
            return {"id": cursor.lastrowid, "school_id": school_id, "name": name, "first_name": first_name, "schedule": schedule}

    def students_for_school(self, school_id):
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT id, name, first_name, schedule FROM students WHERE school_id = ? ORDER BY id",
                (school_id,),
            ).fetchall()
        return [
            {"id": row["id"], "name": row["name"], "first_name": row["first_name"], "schedule": json.loads(row["schedule"])}
            for row in rows
        ]
