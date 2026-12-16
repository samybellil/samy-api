"""Application rules, separate from HTTP and SQL."""

from datetime import datetime

from .repository import SchoolRepository
from .schemas import StudentCreate


class SchoolNotFound(Exception):
    """The requested school does not exist."""


class SchoolService:
    def __init__(self, repository: SchoolRepository):
        self.repository = repository

    def create_school(self, name: str):
        return self.repository.create_school(name)

    def get_school(self, school_id: int):
        school = self.repository.get_school(school_id)
        if school is None:
            raise SchoolNotFound
        return school

    def create_student(self, school_id: int, student: StudentCreate):
        self.get_school(school_id)
        return self.repository.create_student(
            school_id,
            student.name,
            student.first_name,
            student.weekly_schedule(),
        )

    def attendance(self, school_id: int, status: str):
        self.get_school(school_id)
        now = datetime.now().astimezone()
        day = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")[now.weekday()]
        current_time = now.strftime("%H:%M")
        students = self.repository.get_students(school_id)
        students = [
            student for student in students
            if (student["schedule"][day]["arrival"] <= current_time < student["schedule"][day]["departure"])
            == (status == "in")
        ]
        return {
            "school_id": school_id,
            "count": len(students),
            "students": students,
            "as_of": now.isoformat(timespec="seconds"),
        }
