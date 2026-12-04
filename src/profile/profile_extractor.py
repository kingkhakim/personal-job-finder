"""Rule-based profile extractor for Personal Job Finder AI.

Extracts structured information from raw CV text using heuristics and regular
expressions. All extraction is best-effort: missing information is represented
as None or an empty list. No AI or external services are used.

The original raw text is preserved alongside extracted fields so the user can
review and verify before saving.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

# Common degree keywords used to detect education entries.
_DEGREE_KEYWORDS = (
    "bachelor", "master", "phd", "doctorate", "associate", "diploma",
    "sarjana", "magister", "doktor", "smk", "sma", "smp", "sd",
)

# Common certification keywords.
_CERT_KEYWORDS = (
    "certified", "certification", "certificate", "aws", "azure", "gcp",
    "google cloud", "microsoft", "oracle", "cisco", "comptia",
)

# Common language names.
_LANGUAGE_NAMES = (
    "english", "indonesian", "bahasa indonesia", "javanese", "sundanese",
    "chinese", "mandarin", "japanese", "korean", "french", "german",
    "spanish", "arabic", "dutch", "portuguese", "italian", "russian",
)

# A modest, conservative list of known technical skills. This is intentionally
# small so that we do not misclassify random nouns as skills.
_SKILL_KEYWORDS = (
    "python", "java", "javascript", "typescript", "c++", "c#", "ruby", "php",
    "go", "rust", "swift", "kotlin", "scala", "sql", "html", "css",
    "react", "angular", "vue", "django", "flask", "spring", "node.js",
    "express", "laravel", "git", "docker", "kubernetes", "aws", "azure",
    "gcp", "linux", "unix", "jenkins", "terraform", "ansible", "ci/cd",
    "tensorflow", "pytorch", "pandas", "numpy", "tableau", "powerbi",
    "excel", "jira", "confluence", "figma", "sketch", "photoshop",
    "mongodb", "postgresql", "mysql", "redis", "elasticsearch",
)

_EMAIL_REGEX = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)

_PHONE_REGEX = re.compile(
    r"(?:\+?62|0)\s?(?:81[0-9]|82[0-9]|85[0-9]|87[0-9]|88[0-9]|89[0-9]|21|22|26|31|361)\s?[0-9]{3,4}\s?[0-9]{3,4}"
    r"|\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}"
)


@dataclass
class ExtractedProfile:
    """Holds raw extracted text and best-effort parsed fields."""

    raw_text: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None
    skills: list[str] = field(default_factory=list)
    education: list[str] = field(default_factory=list)
    experience: list[str] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)


def _clean_line(line: str) -> str:
    """Strip whitespace and remove common bullet/prefix characters."""
    line = line.strip()
    line = re.sub(r"^[\-•\*\u2022\u2023\u2043\u25E6\u2013\u2014]\s*", "", line)
    return line.strip()


def _is_noise_line(line: str) -> bool:
    """Return True if a line is likely header/footer noise rather than content."""
    if not line:
        return True
    lower = line.lower().strip()
    noise_prefixes = (
        "page ", "copyright", "all rights reserved", "linkedin.com/in/",
        "github.com/", "mailto:", "tel:", "phone:", "email:", "address:",
    )
    return any(lower.startswith(p) for p in noise_prefixes)


def extract_email(text: str) -> Optional[str]:
    """Extract the first email address found in the text."""
    match = _EMAIL_REGEX.search(text)
    return match.group(0) if match else None


def extract_phone(text: str) -> Optional[str]:
    """Extract the first phone number found in the text."""
    match = _PHONE_REGEX.search(text)
    return match.group(0) if match else None


def extract_full_name(text: str) -> Optional[str]:
    """Best-effort extraction of the candidate's full name."""
    section_headers = (
        "summary", "experience", "education", "skills", "certifications",
        "languages", "profile", "objective", "contact", "personal",
    )
    for line in text.splitlines():
        line = _clean_line(line)
        if _is_noise_line(line):
            continue
        lower = line.lower()
        if any(h in lower for h in ("@", "http", "www.", "tel:", "phone:", "email:")):
            continue
        if any(h == lower.strip(":") for h in section_headers):
            continue
        words = line.split()
        if 2 <= len(words) <= 5 and all(w.isalpha() or w.replace("-", "").isalpha() for w in words):
            return line
    return None


def extract_location(text: str) -> Optional[str]:
    """Best-effort extraction of location."""
    cities = (
        "jakarta", "bandung", "surabaya", "medan", "bekasi", "depok", "tangerang",
        "semarang", "yogyakarta", "palembang", "makassar", "batam", "denpasar",
        "remote", "indonesia",
    )
    for line in text.splitlines():
        line = _clean_line(line)
        if not line or _is_noise_line(line):
            continue
        lower = line.lower()
        for city in cities:
            if city in lower:
                return line[:80]
    return None


def extract_skills(text: str) -> list[str]:
    """Extract known technical skills from the text."""
    found: set[str] = set()
    lower_text = text.lower()
    for skill in _SKILL_KEYWORDS:
        pattern = r"(?<![a-z])" + re.escape(skill) + r"(?![a-z])"
        if re.search(pattern, lower_text):
            found.add(skill)
    return sorted(found)


def extract_education(text: str) -> list[str]:
    """Extract education entries."""
    entries: list[str] = []
    for line in text.splitlines():
        line = _clean_line(line)
        if not line:
            continue
        lower = line.lower()
        if any(kw in lower for kw in _DEGREE_KEYWORDS):
            entries.append(line)
    return entries


def extract_experience(text: str) -> list[str]:
    """Extract work-experience entries."""
    entries: list[str] = []
    year_pattern = re.compile(r"(19|20)\d{2}")
    for line in text.splitlines():
        line = _clean_line(line)
        if not line:
            continue
        lower = line.lower()
        if year_pattern.search(line) and any(
            kw in lower for kw in ("engineer", "developer", "analyst", "manager",
                                   "specialist", "intern", "staff", "lead",
                                   "senior", "junior", "consultant")
        ):
            entries.append(line)
    return entries


def extract_certifications(text: str) -> list[str]:
    """Extract certification entries."""
    entries: list[str] = []
    for line in text.splitlines():
        line = _clean_line(line)
        if not line:
            continue
        lower = line.lower()
        # Use word-boundary matching to avoid matching "certification" inside
        # unrelated words like "certifications" used in a negative context.
        if any(
            re.search(r"(?<![a-z])" + re.escape(kw) + r"(?![a-z])", lower)
            for kw in _CERT_KEYWORDS
        ):
            entries.append(line)
    return entries


def extract_languages(text: str) -> list[str]:
    """Extract language mentions."""
    found: set[str] = set()
    lower_text = text.lower()
    for lang in _LANGUAGE_NAMES:
        if re.search(r"(?<![a-z])" + re.escape(lang) + r"(?![a-z])", lower_text):
            found.add(lang)
    return sorted(found)


def extract_summary(text: str) -> Optional[str]:
    """Best-effort extraction of a professional summary."""
    lines = text.splitlines()
    capture = False
    captured: list[str] = []
    section_keywords = ("summary", "professional summary", "profile", "objective")
    for line in lines:
        stripped = _clean_line(line)
        lower = stripped.lower()
        if any(kw == lower.rstrip(":") for kw in section_keywords):
            capture = True
            continue
        if capture:
            if stripped and not _is_noise_line(stripped):
                captured.append(stripped)
            if captured and any(
                kw == lower.rstrip(":")
                for kw in ("experience", "education", "skills", "certifications",
                           "languages", "projects", "achievements")
            ):
                break
    return " ".join(captured).strip() or None


def extract_profile(text: str) -> ExtractedProfile:
    """Run all extractors on the raw text and return an ExtractedProfile."""
    return ExtractedProfile(
        raw_text=text,
        full_name=extract_full_name(text),
        email=extract_email(text),
        phone=extract_phone(text),
        location=extract_location(text),
        summary=extract_summary(text),
        skills=extract_skills(text),
        education=extract_education(text),
        experience=extract_experience(text),
        certifications=extract_certifications(text),
        languages=extract_languages(text),
    )