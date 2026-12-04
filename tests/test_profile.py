"""Phase 2 tests for Personal Job Finder AI — Candidate Profile module.

Uses synthetic PDF and DOCX documents generated in-memory. Tests never modify
the real database or workbook — temporary files are used instead.
"""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import fitz
from docx import Document

from src.profile.cv_parser import (
    extract_text,
    extract_pdf_text,
    extract_docx_text,
    validate_file_extension,
    CVParserError,
    EmptyDocumentError,
    UnsupportedFileExtensionError,
)
from src.profile.profile_extractor import (
    extract_profile,
    extract_email,
    extract_phone,
    extract_full_name,
    extract_skills,
    extract_education,
    extract_experience,
    extract_certifications,
    extract_languages,
    extract_summary,
    ExtractedProfile,
)
from src.profile.profile_manager import (
    save_candidate_profile,
    update_candidate_profile,
    get_candidate_profile,
    get_complete_profile,
    save_skills,
    save_education,
    save_experience,
    save_complete_profile,
)

SAMPLE_CV_TEXT = """John Doe
john.doe@example.com
+62 8123456789
Jakarta, Indonesia

Summary
Experienced software engineer with 5 years of experience in Python and JavaScript.

Experience
Software Engineer at Tech Corp (2020 - 2025)
Senior Developer at StartupXYZ (2018 - 2020)

Education
Bachelor of Computer Science at University of Indonesia (2014 - 2018)

Skills
Python, JavaScript, React, SQL, Docker, AWS

Certifications
AWS Certified Solutions Architect

Languages
English, Indonesian
"""


def _make_pdf(path: Path, text: str) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text)
    doc.save(str(path))
    doc.close()


def _make_docx(path: Path, text: str) -> None:
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    doc.save(str(path))


# ---------------------------------------------------------------------------
# CV Parser Tests
# ---------------------------------------------------------------------------

class TestCVParser(unittest.TestCase):
    """Tests for the CV parser module."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.mkdtemp()
        self.pdf_path = Path(self.tmp_dir) / "sample.pdf"
        self.docx_path = Path(self.tmp_dir) / "sample.docx"
        _make_pdf(self.pdf_path, SAMPLE_CV_TEXT)
        _make_docx(self.docx_path, SAMPLE_CV_TEXT)

    def tearDown(self) -> None:
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_pdf_text_extraction(self) -> None:
        text = extract_pdf_text(self.pdf_path)
        self.assertIn("John Doe", text)
        self.assertIn("john.doe@example.com", text)
        self.assertIn("Python", text)

    def test_docx_text_extraction(self) -> None:
        text = extract_docx_text(self.docx_path)
        self.assertIn("John Doe", text)
        self.assertIn("john.doe@example.com", text)
        self.assertIn("Python", text)

    def test_extract_text_dispatcher(self) -> None:
        pdf_text = extract_text(self.pdf_path)
        docx_text = extract_text(self.docx_path)
        self.assertIn("John Doe", pdf_text)
        self.assertIn("John Doe", docx_text)

    def test_unsupported_extension(self) -> None:
        bad_path = Path(self.tmp_dir) / "sample.txt"
        bad_path.write_text("hello")
        with self.assertRaises(UnsupportedFileExtensionError):
            extract_text(bad_path)

    def test_validate_file_extension(self) -> None:
        validate_file_extension(self.pdf_path)
        validate_file_extension(self.docx_path)
        with self.assertRaises(UnsupportedFileExtensionError):
            validate_file_extension(Path(self.tmp_dir) / "x.exe")

    def test_empty_document(self) -> None:
        empty_pdf = Path(self.tmp_dir) / "empty.pdf"
        doc = fitz.open()
        doc.new_page()
        doc.save(str(empty_pdf))
        doc.close()
        with self.assertRaises(EmptyDocumentError):
            extract_text(empty_pdf)

    def test_file_not_found(self) -> None:
        with self.assertRaises(CVParserError):
            extract_text(Path(self.tmp_dir) / "nonexistent.pdf")


# ---------------------------------------------------------------------------
# Profile Extractor Tests
# ---------------------------------------------------------------------------

class TestProfileExtractor(unittest.TestCase):
    """Tests for rule-based profile extraction."""

    def test_email_extraction(self) -> None:
        self.assertEqual(
            extract_email("Contact me at john.doe@example.com for details."),
            "john.doe@example.com",
        )
        self.assertIsNone(extract_email("No email here."))

    def test_phone_extraction(self) -> None:
        self.assertIsNotNone(extract_phone("Call +62 8123456789 today."))
        self.assertIsNone(extract_phone("No phone number."))

    def test_full_name_extraction(self) -> None:
        name = extract_full_name(SAMPLE_CV_TEXT)
        self.assertEqual(name, "John Doe")

    def test_full_name_missing(self) -> None:
        self.assertIsNone(extract_full_name("john.doe@example.com\n+62 8123456789\n"))

    def test_skills_extraction(self) -> None:
        skills = extract_skills(SAMPLE_CV_TEXT)
        self.assertIn("python", skills)
        self.assertIn("javascript", skills)
        self.assertIn("react", skills)
        self.assertIn("sql", skills)
        self.assertIn("docker", skills)
        self.assertIn("aws", skills)

    def test_skills_empty(self) -> None:
        self.assertEqual(extract_skills("No relevant skills mentioned."), [])

    def test_education_extraction(self) -> None:
        edu = extract_education(SAMPLE_CV_TEXT)
        self.assertTrue(any("Bachelor" in e for e in edu))

    def test_education_empty(self) -> None:
        self.assertEqual(extract_education("No education section."), [])

    def test_experience_extraction(self) -> None:
        exp = extract_experience(SAMPLE_CV_TEXT)
        self.assertTrue(any("Software Engineer" in e for e in exp))

    def test_experience_empty(self) -> None:
        self.assertEqual(extract_experience("No experience section."), [])

    def test_certifications_extraction(self) -> None:
        certs = extract_certifications(SAMPLE_CV_TEXT)
        self.assertTrue(any("AWS Certified" in c for c in certs))

    def test_certifications_empty(self) -> None:
        self.assertEqual(extract_certifications("No certifications."), [])

    def test_languages_extraction(self) -> None:
        langs = extract_languages(SAMPLE_CV_TEXT)
        self.assertIn("english", langs)
        self.assertIn("indonesian", langs)

    def test_languages_empty(self) -> None:
        self.assertEqual(extract_languages("No languages."), [])

    def test_summary_extraction(self) -> None:
        summary = extract_summary(SAMPLE_CV_TEXT)
        self.assertIsNotNone(summary)
        self.assertIn("software engineer", summary.lower())

    def test_summary_missing(self) -> None:
        self.assertIsNone(extract_summary("Just some random text."))

    def test_extract_profile_returns_dataclass(self) -> None:
        result = extract_profile(SAMPLE_CV_TEXT)
        self.assertIsInstance(result, ExtractedProfile)
        self.assertEqual(result.raw_text, SAMPLE_CV_TEXT)
        self.assertEqual(result.full_name, "John Doe")
        self.assertEqual(result.email, "john.doe@example.com")
        self.assertIsNotNone(result.phone)
        self.assertIsInstance(result.skills, list)
        self.assertIsInstance(result.education, list)
        self.assertIsInstance(result.experience, list)


# ---------------------------------------------------------------------------
# Profile Manager Tests
# ---------------------------------------------------------------------------

class TestProfileManager(unittest.TestCase):
    """Tests for profile manager CRUD operations using a temporary database."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = Path(self.tmp_dir) / "test_jobs.db"
        from src.storage.database import init_database
        init_database(self.db_path)

    def tearDown(self) -> None:
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def _conn(self):
        from src.storage.database import get_connection
        return get_connection(self.db_path)

    def test_save_and_retrieve_profile(self) -> None:
        profile_id = save_candidate_profile({
            "full_name": "Jane Smith",
            "email": "jane@example.com",
            "phone": "+62 8123456789",
            "location": "Jakarta",
            "summary": "Test summary",
        }, db_path=self.db_path)

        self.assertIsInstance(profile_id, int)
        profile = get_candidate_profile(profile_id, db_path=self.db_path)
        self.assertIsNotNone(profile)
        self.assertEqual(profile["full_name"], "Jane Smith")
        self.assertEqual(profile["email"], "jane@example.com")

    def test_update_candidate_profile(self) -> None:
        profile_id = save_candidate_profile({
            "full_name": "Original Name",
            "email": "orig@example.com",
        }, db_path=self.db_path)

        result = update_candidate_profile(profile_id, {
            "full_name": "Updated Name",
        }, db_path=self.db_path)
        self.assertTrue(result)

        profile = get_candidate_profile(profile_id, db_path=self.db_path)
        self.assertEqual(profile["full_name"], "Updated Name")
        self.assertEqual(profile["email"], "orig@example.com")

    def test_update_nonexistent_profile(self) -> None:
        result = update_candidate_profile(99999, {"full_name": "X"}, db_path=self.db_path)
        self.assertFalse(result)

    def test_get_nonexistent_profile(self) -> None:
        self.assertIsNone(get_candidate_profile(99999, db_path=self.db_path))

    def test_save_skills(self) -> None:
        profile_id = save_candidate_profile({
            "full_name": "Skill User",
        }, db_path=self.db_path)
        save_skills(profile_id, [
            {"skill_name": "Python", "proficiency_level": "Advanced"},
            {"skill_name": "SQL", "proficiency_level": "Intermediate"},
        ], db_path=self.db_path)

        conn = self._conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM candidate_skills WHERE candidate_profile_id = ?",
                (profile_id,),
            )
            count = cursor.fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(count, 2)

    def test_save_education(self) -> None:
        profile_id = save_candidate_profile({
            "full_name": "Edu User",
        }, db_path=self.db_path)
        save_education(profile_id, [
            {
                "institution": "University of Test",
                "degree": "Bachelor",
                "field_of_study": "Computer Science",
                "start_date": "2014",
                "end_date": "2018",
            },
        ], db_path=self.db_path)

        conn = self._conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM candidate_education WHERE candidate_profile_id = ?",
                (profile_id,),
            )
            count = cursor.fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(count, 1)

    def test_save_experience(self) -> None:
        profile_id = save_candidate_profile({
            "full_name": "Exp User",
        }, db_path=self.db_path)
        save_experience(profile_id, [
            {
                "company": "Test Corp",
                "position": "Engineer",
                "start_date": "2020",
                "end_date": "2023",
                "description": "Built things",
            },
        ], db_path=self.db_path)

        conn = self._conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM candidate_experience WHERE candidate_profile_id = ?",
                (profile_id,),
            )
            count = cursor.fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(count, 1)

    def test_save_complete_profile(self) -> None:
        profile_id = save_complete_profile({
            "full_name": "Complete User",
            "email": "complete@example.com",
            "phone": "+62 8123456789",
            "location": "Jakarta",
            "summary": "A complete profile",
            "skills": [
                {"skill_name": "Python", "proficiency_level": "Advanced"},
            ],
            "education": [
                {
                    "institution": "Test University",
                    "degree": "Bachelor",
                    "field_of_study": "CS",
                    "start_date": "2014",
                    "end_date": "2018",
                },
            ],
            "experience": [
                {
                    "company": "Test Corp",
                    "position": "Engineer",
                    "start_date": "2020",
                    "end_date": "2023",
                    "description": "Built things",
                },
            ],
        }, db_path=self.db_path)

        profile = get_complete_profile(profile_id, db_path=self.db_path)
        self.assertIsNotNone(profile)
        self.assertEqual(profile["full_name"], "Complete User")
        self.assertEqual(len(profile["skills"]), 1)
        self.assertEqual(profile["skills"][0]["skill_name"], "Python")
        self.assertEqual(len(profile["education"]), 1)
        self.assertEqual(profile["education"][0]["institution"], "Test University")
        self.assertEqual(len(profile["experience"]), 1)
        self.assertEqual(profile["experience"][0]["company"], "Test Corp")

    def test_foreign_key_enforcement(self) -> None:
        conn = self._conn()
        try:
            cursor = conn.cursor()
            with self.assertRaises(sqlite3.IntegrityError):
                cursor.execute(
                    "INSERT INTO candidate_skills (candidate_profile_id, skill_name, created_at) VALUES (?, ?, ?)",
                    (99999, "Python", "2024-01-01"),
                )
            conn.rollback()
        finally:
            conn.close()

    def test_no_data_deletion_on_reinit(self) -> None:
        from src.storage.database import init_database
        profile_id = save_candidate_profile({
            "full_name": "Persist User",
        }, db_path=self.db_path)

        init_database(self.db_path)

        profile = get_candidate_profile(profile_id, db_path=self.db_path)
        self.assertIsNotNone(profile)
        self.assertEqual(profile["full_name"], "Persist User")


if __name__ == "__main__":
    unittest.main()