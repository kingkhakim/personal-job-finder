"""SQLite database layer for Personal Job Finder AI.

Handles database initialization, schema creation, and connection management.
All table creation uses IF NOT EXISTS so re-running initialization never deletes
existing user data. Foreign key enforcement is enabled on every connection.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

# Default database path relative to the project root.
DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "database" / "jobs.db"


def get_connection(db_path: Optional[Path | str] = None) -> sqlite3.Connection:
    """Open a SQLite connection with foreign key enforcement enabled.

    Args:
        db_path: Path to the SQLite database file. Defaults to
            data/database/jobs.db relative to the project root.

    Returns:
        A sqlite3.Connection with PRAGMA foreign_keys=ON and row_factory set.
    """
    if db_path is None:
        db_path = DEFAULT_DB_PATH

    db_path = Path(db_path)
    # Ensure the parent directory exists.
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_database(db_path: Optional[Path | str] = None) -> None:
    """Create all required tables if they do not already exist.

    This function is idempotent: calling it multiple times never drops or
    modifies existing tables or data. It only creates missing tables.

    Args:
        db_path: Optional path to the SQLite database file.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()

        # 1. candidate_profile
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS candidate_profile (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                location TEXT,
                summary TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # 2. candidate_skills
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS candidate_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_profile_id INTEGER NOT NULL,
                skill_name TEXT NOT NULL,
                proficiency_level TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (candidate_profile_id) REFERENCES candidate_profile(id) ON DELETE CASCADE
            )
            """
        )

        # 3. candidate_experience
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS candidate_experience (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_profile_id INTEGER NOT NULL,
                company TEXT NOT NULL,
                position TEXT NOT NULL,
                start_date TEXT,
                end_date TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (candidate_profile_id) REFERENCES candidate_profile(id) ON DELETE CASCADE
            )
            """
        )

        # 4. candidate_education
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS candidate_education (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_profile_id INTEGER NOT NULL,
                institution TEXT NOT NULL,
                degree TEXT,
                field_of_study TEXT,
                start_date TEXT,
                end_date TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (candidate_profile_id) REFERENCES candidate_profile(id) ON DELETE CASCADE
            )
            """
        )

        # 5. job_preferences
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS job_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_profile_id INTEGER NOT NULL,
                job_title TEXT,
                location TEXT,
                min_salary INTEGER,
                max_salary INTEGER,
                currency TEXT DEFAULT 'IDR',
                work_type TEXT,
                remote_ok INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (candidate_profile_id) REFERENCES candidate_profile(id) ON DELETE CASCADE
            )
            """
        )

        # 6. jobs
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_name TEXT NOT NULL,
                external_job_id TEXT,
                title TEXT NOT NULL,
                company TEXT,
                location TEXT,
                salary TEXT,
                job_url TEXT,
                description TEXT,
                posted_date TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source_name, external_job_id)
            )
            """
        )

        # 7. source_records
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS source_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_name TEXT NOT NULL,
                search_query TEXT,
                search_date TEXT,
                jobs_found INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # 8. job_matches
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS job_matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                match_score REAL,
                match_reasons TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
            )
            """
        )

        # 9. saved_jobs
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                candidate_profile_id INTEGER NOT NULL,
                saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notes TEXT,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                FOREIGN KEY (candidate_profile_id) REFERENCES candidate_profile(id) ON DELETE CASCADE
            )
            """
        )

        # 10. applications
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                candidate_profile_id INTEGER NOT NULL,
                application_date TEXT,
                status TEXT,
                cover_letter TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                FOREIGN KEY (candidate_profile_id) REFERENCES candidate_profile(id) ON DELETE CASCADE
            )
            """
        )

        # 11. search_logs
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS search_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_name TEXT NOT NULL,
                search_query TEXT,
                results_count INTEGER DEFAULT 0,
                searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()
    print("Database initialized successfully.")