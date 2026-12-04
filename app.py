"""Personal Job Finder AI — Candidate Profile Interface.

Streamlit application for uploading CVs, reviewing extracted information,
editing profile fields, and saving verified data to SQLite.
"""

from __future__ import annotations

from pathlib import Path
import tempfile

import streamlit as st

from src.profile.cv_parser import (
    extract_text,
    CVParserError,
    EmptyDocumentError,
    UnsupportedFileExtensionError,
)
from src.profile.profile_extractor import extract_profile
from src.profile.profile_manager import (
    save_complete_profile,
    get_complete_profile,
    update_candidate_profile,
    save_skills,
    save_education,
    save_experience,
)


st.set_page_config(page_title="Personal Job Finder AI — Profile", page_icon="💼")

st.title("💼 Personal Job Finder AI — Candidate Profile")
st.markdown(
    "Upload your CV (PDF or DOCX), review the extracted information, "
    "and save your verified profile."
)

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------
if "extracted" not in st.session_state:
    st.session_state.extracted = None
if "raw_text" not in st.session_state:
    st.session_state.raw_text = ""
if "profile_id" not in st.session_state:
    st.session_state.profile_id = None


def _clear_extraction() -> None:
    st.session_state.extracted = None
    st.session_state.raw_text = ""
    st.session_state.profile_id = None


# ---------------------------------------------------------------------------
# CV Upload Section
# ---------------------------------------------------------------------------
st.header("1. Upload CV")
uploaded = st.file_uploader("Choose a PDF or DOCX file", type=["pdf", "docx"])

if uploaded is not None:
    suffix = Path(uploaded.name).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded.read())
        tmp_path = tmp.name

    try:
        raw_text = extract_text(tmp_path)
        st.session_state.raw_text = raw_text
        st.session_state.extracted = extract_profile(raw_text)
        st.success(f"Successfully extracted text from {uploaded.name}")
    except EmptyDocumentError as exc:
        st.error(str(exc))
        _clear_extraction()
    except UnsupportedFileExtensionError as exc:
        st.error(str(exc))
        _clear_extraction()
    except CVParserError as exc:
        st.error(f"Failed to parse CV: {exc}")
        _clear_extraction()
    finally:
        Path(tmp_path).unlink(missing_ok=True)

# ---------------------------------------------------------------------------
# Raw Text Preview
# ---------------------------------------------------------------------------
if st.session_state.raw_text:
    st.header("2. Extracted Text Preview")
    with st.expander("View raw extracted text", expanded=False):
        st.text_area("Raw text", st.session_state.raw_text, height=300)

# ---------------------------------------------------------------------------
# Profile Review & Edit
# ---------------------------------------------------------------------------
if st.session_state.extracted is not None:
    extracted = st.session_state.extracted

    st.header("3. Review & Edit Extracted Profile")
    st.info("Review the fields below. Edit anything that is incorrect before saving.")

    full_name = st.text_input("Full Name", value=extracted.full_name or "")
    email = st.text_input("Email", value=extracted.email or "")
    phone = st.text_input("Phone", value=extracted.phone or "")
    location = st.text_input("Location", value=extracted.location or "")
    summary = st.text_area("Summary", value=extracted.summary or "", height=100)

    st.subheader("Skills")
    skills_text = st.text_area(
        "Skills (one per line)",
        value="\n".join(extracted.skills),
        height=100,
        help="Enter one skill per line. Edit or remove any incorrect entries.",
    )
    skills_list = [s.strip() for s in skills_text.splitlines() if s.strip()]

    st.subheader("Education")
    edu_text = st.text_area(
        "Education (one entry per line)",
        value="\n".join(extracted.education),
        height=100,
        help="Enter one education entry per line.",
    )
    education_list = [
        {"institution": e.strip(), "degree": "", "field_of_study": "", "start_date": "", "end_date": ""}
        for e in edu_text.splitlines() if e.strip()
    ]

    st.subheader("Work Experience")
    exp_text = st.text_area(
        "Experience (one entry per line)",
        value="\n".join(extracted.experience),
        height=100,
        help="Enter one experience entry per line.",
    )
    experience_list = [
        {"company": e.strip(), "position": "", "start_date": "", "end_date": "", "description": ""}
        for e in exp_text.splitlines() if e.strip()
    ]

    st.subheader("Certifications")
    cert_text = st.text_area(
        "Certifications (one per line)",
        value="\n".join(extracted.certifications),
        height=80,
    )
    certifications_list = [c.strip() for c in cert_text.splitlines() if c.strip()]

    st.subheader("Languages")
    lang_text = st.text_area(
        "Languages (one per line)",
        value="\n".join(extracted.languages),
        height=80,
    )
    languages_list = [l.strip() for l in lang_text.splitlines() if l.strip()]

    st.divider()
    col1, col2 = st.columns([1, 3])

    with col1:
        if st.button("💾 Save Verified Profile", type="primary", use_container_width=True):
            profile_data = {
                "full_name": full_name or None,
                "email": email or None,
                "phone": phone or None,
                "location": location or None,
                "summary": summary or None,
                "skills": [{"skill_name": s, "proficiency_level": ""} for s in skills_list],
                "education": education_list,
                "experience": experience_list,
            }

            try:
                if st.session_state.profile_id is None:
                    new_id = save_complete_profile(profile_data)
                    st.session_state.profile_id = new_id
                    st.success(f"Profile saved successfully (ID: {new_id}).")
                else:
                    update_candidate_profile(st.session_state.profile_id, {
                        "full_name": profile_data["full_name"],
                        "email": profile_data["email"],
                        "phone": profile_data["phone"],
                        "location": profile_data["location"],
                        "summary": profile_data["summary"],
                    })
                    save_skills(st.session_state.profile_id, profile_data["skills"])
                    save_education(st.session_state.profile_id, profile_data["education"])
                    save_experience(st.session_state.profile_id, profile_data["experience"])
                    st.success(f"Profile updated successfully (ID: {st.session_state.profile_id}).")
            except Exception as exc:
                st.error(f"Failed to save profile: {exc}")

    with col2:
        if st.button("🔄 Upload Another CV", use_container_width=True):
            _clear_extraction()
            st.rerun()

# ---------------------------------------------------------------------------
# Existing Profile Lookup
# ---------------------------------------------------------------------------
st.header("4. Load Existing Profile")
existing_id = st.number_input("Enter Profile ID to load", min_value=1, value=1, step=1)

if st.button("Load Profile"):
    try:
        profile = get_complete_profile(int(existing_id))
        if profile is None:
            st.warning(f"No profile found with ID {existing_id}.")
        else:
            st.session_state.profile_id = int(existing_id)
            st.session_state.extracted = type("E", (), {
                "full_name": profile.get("full_name"),
                "email": profile.get("email"),
                "phone": profile.get("phone"),
                "location": profile.get("location"),
                "summary": profile.get("summary"),
                "skills": [s["skill_name"] for s in profile.get("skills", [])],
                "education": [e["institution"] for e in profile.get("education", [])],
                "experience": [e["company"] for e in profile.get("experience", [])],
                "certifications": [],
                "languages": [],
            })()
            st.session_state.raw_text = ""
            st.success(f"Loaded profile ID {existing_id}.")
    except Exception as exc:
        st.error(f"Failed to load profile: {exc}")


if st.session_state.profile_id is not None:
    st.caption(f"Active profile ID: {st.session_state.profile_id}")