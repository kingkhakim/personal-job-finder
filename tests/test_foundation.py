"""Foundation tests for Personal Job Finder AI.

Tests use temporary files so the real database and workbook are never
modified. Covers:
  - Database initialization
  - Repeated database initialization (idempotency)
  - Workbook creation
  - Expected worksheet names
"""

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.storage.database import init_database, get_connection
from src.export.excel_exporter import init_workbook, SHEET_NAMES


class TestDatabaseInit(unittest.TestCase):
    """Tests for SQLite database initialization."""

    def setUp(self) -> None:
        """Create a temporary database path for each test."""
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = Path(self.tmp_dir) / "test_jobs.db"

    def test_database_creates_all_tables(self) -> None:
        """init_database should create all 11 required tables."""
        init_database(self.db_path)

        expected_tables = {
            "candidate_profile",
            "candidate_skills",
            "candidate_experience",
            "candidate_education",
            "job_preferences",
            "jobs",
            "source_records",
            "job_matches",
            "saved_jobs",
            "applications",
            "search_logs",
        }

        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            actual_tables = {row[0] for row in cursor.fetchall()}
        finally:
            conn.close()

        self.assertTrue(expected_tables.issubset(actual_tables),
                        f"Missing tables: {expected_tables - actual_tables}")

    def test_database_has_foreign_keys_enabled(self) -> None:
        """Foreign key enforcement should be ON on connections."""
        init_database(self.db_path)
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys")
            result = cursor.fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(result, 1, "Foreign keys should be enabled")

    def test_repeated_init_is_idempotent(self) -> None:
        """Running init_database twice should not error or delete data."""
        init_database(self.db_path)

        # Insert a row into candidate_profile to simulate existing user data.
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO candidate_profile (full_name, email) VALUES (?, ?)",
                ("Test User", "test@example.com"),
            )
            conn.commit()
            profile_id = cursor.lastrowid
        finally:
            conn.close()

        # Run init again — should succeed and preserve the row.
        init_database(self.db_path)

        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM candidate_profile WHERE id = ?",
                (profile_id,),
            )
            count = cursor.fetchone()[0]
        finally:
            conn.close()

        self.assertEqual(count, 1, "Existing row should survive re-initialization")

    def test_parameterized_insert_and_query(self) -> None:
        """The database should work with parameterized queries."""
        init_database(self.db_path)
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO candidate_profile (full_name, email, location) VALUES (?, ?, ?)",
                ("Alice", "alice@example.com", "Jakarta"),
            )
            conn.commit()
            new_id = cursor.lastrowid

            cursor.execute(
                "SELECT full_name FROM candidate_profile WHERE id = ?",
                (new_id,),
            )
            row = cursor.fetchone()
        finally:
            conn.close()

        self.assertIsNotNone(row)
        self.assertEqual(row["full_name"], "Alice")


class TestExcelWorkbook(unittest.TestCase):
    """Tests for Excel workbook creation."""

    def setUp(self) -> None:
        """Create a temporary workbook path for each test."""
        self.tmp_dir = tempfile.mkdtemp()
        self.xlsx_path = Path(self.tmp_dir) / "test_job_finder.xlsx"

    def test_workbook_creates_all_sheets(self) -> None:
        """init_workbook should create all 7 expected worksheets."""
        result_path = init_workbook(self.xlsx_path)
        self.assertTrue(result_path.exists(), "Workbook file should be created")

        from openpyxl import load_workbook
        wb = load_workbook(self.xlsx_path)
        actual_sheets = set(wb.sheetnames)

        for expected in SHEET_NAMES:
            self.assertIn(expected, actual_sheets,
                          f"Missing sheet: {expected}")

    def test_expected_worksheet_names(self) -> None:
        """The workbook should contain exactly the expected sheets."""
        init_workbook(self.xlsx_path)
        from openpyxl import load_workbook
        wb = load_workbook(self.xlsx_path)
        self.assertEqual(set(wb.sheetnames), set(SHEET_NAMES),
                         f"Sheet names mismatch: {wb.sheetnames} vs {SHEET_NAMES}")

    def test_repeated_init_preserves_existing_workbook(self) -> None:
        """Running init_workbook twice should not fail."""
        init_workbook(self.xlsx_path)
        # Second call should not raise.
        init_workbook(self.xlsx_path)

        from openpyxl import load_workbook
        wb = load_workbook(self.xlsx_path)
        self.assertEqual(set(wb.sheetnames), set(SHEET_NAMES))


if __name__ == "__main__":
    unittest.main()