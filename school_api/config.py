"""Runtime configuration read from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8000
    database_path: Path = Path("school.db")

    @classmethod
    def from_env(cls):
        return cls(
            host=os.environ.get("SCHOOL_API_HOST", "127.0.0.1"),
            port=int(os.environ.get("SCHOOL_API_PORT", "8000")),
            database_path=Path(os.environ.get("SCHOOL_DB_PATH", "school.db")),
        )
