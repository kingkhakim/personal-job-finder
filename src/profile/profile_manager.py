"""Profile manager for Personal Job Finder AI.

Handles CRUD operations for candidate profiles and related records
(skills, education, work experience) using the existing SQLite schema.
All writes use parameterized SQL and transactions. Existing data is
never deleted.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from src.storage.database import get_connection


def _now_iso() -> str:
    """Return current UTC time as ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()


def save_candidate_profile(profile_data: dict, db_path: Optional[Path | str] = None) -> int:
    """Insert a new candidate profile and return its ID.

    Args:
        profile_data: Dict with keys full_name, email, phone, location, summary.
        db_path: Optional path to the SQLite database file.

    Returns:
        The newly created candidate_profile id.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        now = _now_iso()
        cursor.execute(
            """
            INSERT INTO candidate_profile (full_name, email, phone, location, summary, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                profile_data.get("full_name"),
                profile_data.get("email"),
                profile_data.get("phone"),
                profile_data.get("location"),
                profile_data.get("summary"),
                now,
                now,
            ),
        )
        profile_id = cursor.lastrowid
        conn.commit()
        return profile_id
    finally:
        conn.close()


def update_candidate_profile(profile_id: int, profile_data: dict, db_path: Optional[Path | str] = None) -> bool:
    """Update an existing candidate profile.

    Args:
        profile_id: The candidate_profile id to update.
        profile_data: Dict with fields to update.
        db_path: Optional path to the SQLite database file.

    Returns:
        True if a row was updated, False if no profile with that id exists.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        now = _now_iso()
        cursor.execute(
            """
            UPDATE candidate_profile
            SET full_name = COALESCE(?, full_name),
                email = COALESCE(?, email),
                phone = COALESCE(?, phone),
                location = COALESCE(?, location),
                summary = COALESCE(?, summary),
                updated_at = ?
            WHERE id = ?
            """,
            (
                profile_data.get("full_name"),
                profile_data.get("email"),
                profile_data.get("phone"),
                profile_data.get("location"),
                profile_data.get("summary"),
                now,
                profile_id,
            ),
        )
        updated = cursor.rowcount > 0
        conn.commit()
        return updated
    finally:
        conn.close()


def get_candidate_profile(profile_id: int, db_path: Optional[Path | str] = None) -> Optional[dict]:
    """Retrieve a candidate profile by ID.

    Args:
        profile_id: The candidate_profile id.
        db_path: Optional path to the SQLite database file.

    Returns:
        Dict with profile fields, or None if not found.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM candidate_profile WHERE id = ?",
            (profile_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_complete_profile(profile_id: int, db_path: Optional[Path | str] = None) -> Optional[dict]:
    """Retrieve a candidate profile with all related records.

    Args:
        profile_id: The candidate_profile id.
        db_path: Optional path to the SQLite database file.

    Returns:
        Dict with profile, skills, education, and experience lists,
        or None if the profile does not exist.
    """
    profile = get_candidate_profile(profile_id, db_path=db_path)
    if profile is None:
        return None

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT skill_name, proficiency_level FROM candidate_skills WHERE candidate_profile_id = ?",
            (profile_id,),
        )
        profile["skills"] = [
            {"skill_name": row["skill_name"], "proficiency_level": row["proficiency_level"]}
            for row in cursor.fetchall()
        ]

        cursor.execute(
            "SELECT institution, degree, field_of_study, start_date, end_date FROM candidate_education WHERE candidate_profile_id = ?",
            (profile_id,),
        )
        profile["education"] = [
            {
                "institution": row["institution"],
                "degree": row["degree"],
                "field_of_study": row["field_of_study"],
                "start_date": row["start_date"],
                "end_date": row["end_date"],
            }
            for row in cursor.fetchall()
        ]

        cursor.execute(
            "SELECT company, position, start_date, end_date, description FROM candidate_experience WHERE candidate_profile_id = ?",
            (profile_id,),
        )
        profile["experience"] = [
            {
                "company": row["company"],
                "position": row["position"],
                "start_date": row["start_date"],
                "end_date": row["end_date"],
                "description": row["description"],
            }
            for row in cursor.fetchall()
        ]

        return profile
    finally:
        conn.close()


def save_skills(profile_id: int, skills: list[dict], db_path: Optional[Path | str] = None) -> None:
    """Save skills for a candidate profile.

    Existing skills for the profile are left intact; new skills are appended.

    Args:
        profile_id: The candidate_profile id.
        skills: List of dicts with keys skill_name and optional proficiency_level.
        db_path: Optional path to the SQLite database file.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        now = _now_iso()
        for skill in skills:
            cursor.execute(
                """
                INSERT INTO candidate_skills (candidate_profile_id, skill_name, proficiency_level, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    profile_id,
                    skill.get("skill_name"),
                    skill.get("proficiency_level"),
                    now,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def save_education(profile_id: int, education: list[dict], db_path: Optional[Path | str] = None) -> None:
    """Save education records for a candidate profile.

    Args:
        profile_id: The candidate_profile id.
        education: List of dicts with education fields.
        db_path: Optional path to the SQLite database file.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        now = _now_iso()
        for edu in education:
            cursor.execute(
                """
                INSERT INTO candidate_education (candidate_profile_id, institution, degree, field_of_study, start_date, end_date, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    edu.get("institution"),
                    edu.get("degree"),
                    edu.get("field_of_study"),
                    edu.get("start_date"),
                    edu.get("end_date"),
                    now,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def save_experience(profile_id: int, experience: list[dict], db_path: Optional[Path | str] = None) -> None:
    """Save work experience records for a candidate profile.

    Args:
        profile_id: The candidate_profile id.
        experience: List of dicts with experience fields.
        db_path: Optional path to the SQLite database file.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        now = _now_iso()
        for exp in experience:
            cursor.execute(
                """
                INSERT INTO candidate_experience (candidate_profile_id, company, position, start_date, end_date, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    exp.get("company"),
                    exp.get("position"),
                    exp.get("start_date"),
                    exp.get("end_date"),
                    exp.get("description"),
                    now,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def save_complete_profile(profile_data: dict, db_path: Optional[Path | str] = None) -> int:
    """Save a complete candidate profile with skills, education, and experience.

    Uses a single transaction so all inserts succeed or none do.

    Args:
        profile_data: Dict with full_name, email, phone, location, summary,
            skills, education, experience.
        db_path: Optional path to the SQLite database file.

    Returns:
        The newly created candidate_profile id.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        now = _now_iso()

        cursor.execute(
            """
            INSERT INTO candidate_profile (full_name, email, phone, location, summary, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                profile_data.get("full_name"),
                profile_data.get("email"),
                profile_data.get("phone"),
                profile_data.get("location"),
                profile_data.get("summary"),
                now,
                now,
            ),
        )
        profile_id = cursor.lastrowid

        for skill in profile_data.get("skills", []):
            cursor.execute(
                """
                INSERT INTO candidate_skills (candidate_profile_id, skill_name, proficiency_level, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (profile_id, skill.get("skill_name"), skill.get("proficiency_level"), now),
            )

        for edu in profile_data.get("education", []):
            cursor.execute(
                """
                INSERT INTO candidate_education (candidate_profile_id, institution, degree, field_of_study, start_date, end_date, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    edu.get("institution"),
                    edu.get("degree"),
                    edu.get("field_of_study"),
                    edu.get("start_date"),
                    edu.get("end_date"),
                    now,
                ),
            )

        for exp in profile_data.get("experience", []):
            cursor.execute(
                """
                INSERT INTO candidate_experience (candidate_profile_id, company, position, start_date, end_date, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    exp.get("company"),
                    exp.get("position"),
                    exp.get("start_date"),
                    exp.get("end_date"),
                    exp.get("description"),
                    now,
                ),
            )

        conn.commit()
        return profile_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()