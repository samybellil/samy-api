"""Application use cases, independent from HTTP and SQLite details."""

from datetime import datetime

from .validation import DAYS, parse_student, required_text


class NotFoundError(LookupError):
    """Raised when a requested school does not exist."""


class SchoolService:
    def __init__(self, repository):
        self.repository = repository

    def create_school(self, payload):
        name = required_text(payload.get("name"), "name")
        return self.repository.create_school(name)

    def get_school(self, school_id):
        school = self.repository.get_school(school_id)
        if school is None:
            raise NotFoundError("School not found")
        return school

    def create_student(self, school_id, payload):
        if not self.repository.school_exists(school_id):
            raise NotFoundError("School not found")
        name, first_name, schedule = parse_student(payload)
        return self.repository.create_student(school_id, name, first_name, schedule)

    def attendance(self, school_id, status, now=None):
        if status not in ("in", "out"):
            raise ValueError("status must be 'in' or 'out'")
        if not self.repository.school_exists(school_id):
            raise NotFoundError("School not found")

        now = now or datetime.now().astimezone()
        day = DAYS[now.weekday()]
        current_time = now.strftime("%H:%M")
        students = self.repository.students_for_school(school_id)
        matching = [
            student
            for student in students
            if (student["schedule"][day]["arrival"] <= current_time < student["schedule"][day]["departure"])
            == (status == "in")
        ]
        return {
            "school_id": school_id,
            "count": len(matching),
            "students": matching,
            "as_of": now.isoformat(timespec="seconds"),
        }
