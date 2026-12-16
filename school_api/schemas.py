"""Request and response models used by the API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


Day = Literal[
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche",
]
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
FRENCH_DAYS = dict(zip(("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"), WEEKDAYS))
TIME_PATTERN = r"^(?:[01]\d|2[0-3]):[0-5]\d$"


class SchoolCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, description="Nom de l'école")


class SchoolRead(SchoolCreate):
    id: int


class ScheduleEntry(BaseModel):
    day: Day = Field(description="Jour de la semaine (anglais ou français)")
    arrival: str = Field(pattern=TIME_PATTERN, examples=["08:30"])
    departure: str = Field(pattern=TIME_PATTERN, examples=["16:30"])

    @model_validator(mode="after")
    def departure_is_after_arrival(self):
        if self.departure <= self.arrival:
            raise ValueError("L'heure de départ doit être après l'heure d'arrivée")
        return self

    def english_day(self):
        return FRENCH_DAYS.get(self.day, self.day)


class StudentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, description="Nom de famille")
    first_name: str = Field(min_length=1, description="Prénom")
    schedule: list[ScheduleEntry] = Field(min_length=7, max_length=7)

    @model_validator(mode="after")
    def has_each_weekday_once(self):
        days = [entry.english_day() for entry in self.schedule]
        if set(days) != set(WEEKDAYS) or len(days) != len(set(days)):
            raise ValueError("L'horaire doit contenir chacun des sept jours une seule fois")
        return self

    def weekly_schedule(self):
        return {
            entry.english_day(): {"arrival": entry.arrival, "departure": entry.departure}
            for entry in self.schedule
        }


class DailySchedule(BaseModel):
    arrival: str = Field(pattern=TIME_PATTERN)
    departure: str = Field(pattern=TIME_PATTERN)


class StudentRead(BaseModel):
    id: int
    school_id: int
    name: str
    first_name: str
    schedule: dict[str, DailySchedule]


class AttendanceRead(BaseModel):
    school_id: int
    count: int
    students: list[StudentRead]
    as_of: str = Field(description="Heure locale du serveur au moment du calcul")
