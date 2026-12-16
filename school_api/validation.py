"""Request validation and schedule parsing."""

from datetime import time
import re


DAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
DAY_ALIASES = {
    "lundi": "monday",
    "mardi": "tuesday",
    "mercredi": "wednesday",
    "jeudi": "thursday",
    "vendredi": "friday",
    "samedi": "saturday",
    "dimanche": "sunday",
}


class ValidationError(ValueError):
    """Raised when a JSON request does not match the API contract."""


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"'{field}' must be a non-empty string")
    return value.strip()


def parse_student(payload):
    if not isinstance(payload, dict):
        raise ValidationError("The request body must be a JSON object")
    name = required_text(payload.get("name"), "name")
    first_name = required_text(payload.get("first_name"), "first_name")
    raw_schedule = payload.get("schedule")
    if not isinstance(raw_schedule, list) or len(raw_schedule) != 7:
        raise ValidationError("'schedule' must contain exactly 7 day entries")

    schedule = {}
    for entry in raw_schedule:
        if not isinstance(entry, dict):
            raise ValidationError("Each schedule entry must be a JSON object")
        raw_day = entry.get("day")
        if not isinstance(raw_day, str):
            raise ValidationError("Each schedule entry needs a valid 'day'")
        day = DAY_ALIASES.get(raw_day.strip().lower(), raw_day.strip().lower())
        if day not in DAYS:
            raise ValidationError(f"Unknown day '{raw_day}'")
        if day in schedule:
            raise ValidationError(f"Duplicate schedule entry for '{day}'")
        arrival = parse_time(entry.get("arrival"), f"{day}.arrival")
        departure = parse_time(entry.get("departure"), f"{day}.departure")
        if departure <= arrival:
            raise ValidationError(f"'{day}.departure' must be later than arrival")
        schedule[day] = {"arrival": arrival.strftime("%H:%M"), "departure": departure.strftime("%H:%M")}

    if set(schedule) != set(DAYS):
        raise ValidationError("'schedule' must contain each weekday exactly once")
    return name, first_name, schedule


def parse_time(value, field):
    if not isinstance(value, str) or re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value) is None:
        raise ValidationError(f"'{field}' must use the HH:MM format")
    try:
        return time.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError(f"'{field}' must use a valid HH:MM time") from exc
