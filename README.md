# Personal Job Finder AI — Foundation Phase

A single-user, local Python application that helps you track job applications
across multiple Indonesian job portals. This is the **foundation phase** — it sets
up the configuration, SQLite database, and Excel export infrastructure. No job
scraping or portal integrations are implemented yet.

## Target Job Sources

The following six job portals are configured as targets (scraping not yet implemented):

1. JobStreet
2. Glints
3. LinkedIn
4. Karir.com
5. Dealls
6. Kalibrr

## Project Structure

```
personal-job-finder/
├── .env.example            # Template for environment variables (copy to .env)
├── .gitignore              # Git ignore rules
├── README.md               # This file
├── app.py                    # Streamlit candidate profile interface
├── main.py                   # Application entry point — initializes DB and Excel
├── requirements.txt          # Pinned Python package versions
├── config/
│   ├── settings.yaml         # App settings (timezone: Asia/Jakarta, paths)
│   ├── preferences.yaml      # User job preferences (roles, locations, salary)
│   └── sources.yaml          # Six target job sources with enabled flags
├── data/
│   ├── cv/                   # Place your CV/resume here
│   ├── database/             # SQLite database (jobs.db) lives here
│   ├── exports/              # Excel exports live here
│   └── imports/              # Place external imports here
├── logs/                     # Application log files
├── src/
│   ├── export/
│   │   └── excel_exporter.py # Generates Personal_Job_Finder.xlsx (7 sheets)
│   ├── profile/
│   │   ├── __init__.py
│   │   ├── cv_parser.py        # PDF/DOCX text extraction
│   │   ├── profile_extractor.py # Rule-based field extraction
│   │   └── profile_manager.py  # SQLite CRUD for profile data
│   └── storage/
│       └── database.py       # SQLite database layer (11 tables)
└── tests/
    ├── __init__.py
    ├── test_foundation.py    # Tests for DB init and workbook creation
    └── test_profile.py       # Tests for CV parser, extractor, and manager
```

## Prerequisites

- Windows 10/11
- Python 3.14 (or later)
- A virtual environment (`.venv`) is recommended

## Installation

### 1. Clone or open the project

Open the project folder in VS Code:

```powershell
# In PowerShell, from the project root:
code .
```

### 2. Activate the virtual environment

The virtual environment is already created at `.venv`. Activate it in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

If you see an execution policy error, run this first (admin PowerShell):

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then retry activation:

```powershell
.\.venv\Scripts\Activate.ps1
```

You should see `(.venv)` prefixed in your PowerShell prompt.

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

The required packages (`pandas`, `openpyxl`, `pyyaml`, `python-dotenv`, `streamlit`)
are already pinned in `requirements.txt`.

## Configuration

### Environment variables

Copy `.env.example` to `.env` and adjust as needed:

```powershell
copy .env.example .env
```

Then edit `.env` with your preferred settings. The default timezone is **Asia/Jakarta**.

### YAML config files

Review and adjust the files under `config/`:

- `config/settings.yaml` — app name, version, timezone, database/export paths
- `config/preferences.yaml` — your desired job titles, locations, salary range
- `config/sources.yaml` — the six target job portals (all enabled by default)

## Running the Application

### Initialize the foundation

Run the initialization script from the project root:

```powershell
python main.py
```

Expected output:

```text
============================================================
Personal Job Finder AI — Foundation Initialization
============================================================

[1/2] Initializing SQLite database at: data/database/jobs.db
    ✓ Database initialized successfully.

[2/2] Initializing Excel workbook at: data/exports/Personal_Job_Finder.xlsx
    ✓ Excel workbook initialized successfully.

============================================================
Initialization complete! You can now start using the application.
============================================================
```

This creates:

- `data/database/jobs.db` — SQLite database with 11 tables
- `data/exports/Personal_Job_Finder.xlsx` — Excel workbook with 7 sheets

### Re-running initialization

The script is **idempotent**. Running `python main.py` again will not delete
any existing data — it only creates missing tables/sheets.

## Running Tests

Tests use Python's built-in `unittest` framework and temporary files, so they
never modify the real database or workbook.

From the project root (with `.venv` activated):

```powershell
python -m unittest discover -s tests -v
```

Expected output (all tests should pass):

```text
test_database_creates_all_tables (tests.test_foundation.TestDatabaseInit) ... ok
test_database_has_foreign_keys_enabled (tests.test_foundation.TestDatabaseInit) ... ok
test_parameterized_insert_and_query (tests.test_foundation.TestDatabaseInit) ... ok
test_repeated_init_is_idempotent (tests.test_foundation.TestDatabaseInit) ... ok
test_expected_worksheet_names (tests.test_foundation.TestExcelWorkbook) ... ok
test_repeated_init_preserves_existing_workbook (tests.test_foundation.TestExcelWorkbook) ... ok
test_workbook_creates_all_sheets (tests.test_foundation.TestExcelWorkbook) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.xxxs

OK
```

### Test coverage

| Test | What it verifies |
|------|-----------------|
| `test_database_creates_all_tables` | All 11 tables are created |
| `test_database_has_foreign_keys_enabled` | `PRAGMA foreign_keys` is ON |
| `test_repeated_init_is_idempotent` | Re-running init preserves existing rows |
| `test_parameterized_insert_and_query` | Parameterized SQL works correctly |
| `test_workbook_creates_all_sheets` | All 7 worksheets exist |
| `test_expected_worksheet_names` | Sheet names match exactly |
| `test_repeated_init_preserves_existing_workbook` | Re-running init doesn't break the workbook |

## Excel Workbook Sheets

The generated `Personal_Job_Finder.xlsx` contains these sheets:

| Sheet | Purpose |
|-------|---------|
| Dashboard | Summary metrics with formulas referencing other sheets |
| All Jobs | All tracked job listings |
| Best Matches | Jobs with match scores and reasons |
| Candidate Profile | Your profile information |
| Saved Jobs | Jobs you've saved for later |
| Application Tracker | Job applications and their status |
| Search Logs | History of searches performed per source |

Data sheets (All Jobs, Best Matches, Candidate Profile, Saved Jobs,
Application Tracker, Search Logs) have frozen header rows and auto-filters.

## Database Tables

The SQLite database (`data/database/jobs.db`) contains these tables:

| Table | Purpose |
|-------|---------|
| candidate_profile | Your personal profile |
| candidate_skills | Your skills with proficiency levels |
| candidate_experience | Your work history |
| candidate_education | Your education history |
| job_preferences | Your job search preferences |
| jobs | Job listings from all sources |
| source_records | Per-source search records |
| job_matches | Match scores between jobs and your profile |
| saved_jobs | Jobs you've saved |
| applications | Applications you've submitted |
| search_logs | Search history |

Foreign keys are enforced (`ON DELETE CASCADE`) and all writes use
parameterized queries.

## What's Not Implemented Yet (Future Phases)

- ❌ Job scraping / portal integrations
- ❌ API keys or external service credentials
- ❌ Matching algorithm
- ❌ Application tracking UI beyond the profile interface

## Phase 2 — Candidate Profile & CV Parser

### New Dependencies

Install the additional packages required for CV parsing:

```powershell
pip install -r requirements.txt
```

The new dependencies are:

- **pymupdf** — PDF text extraction
- **python-docx** — DOCX text extraction

### Running the Profile Interface

Start the Streamlit application:

```powershell
streamlit run app.py
```

This opens a local web interface where you can:

1. **Upload a CV** — Select a PDF or DOCX resume file.
2. **Preview extracted text** — Review the raw text extracted from the document.
3. **Review extracted fields** — Name, email, phone, location, summary, skills, education, experience, certifications, and languages are extracted using rule-based heuristics.
4. **Edit fields** — Correct any extraction errors before saving.
5. **Save verified profile** — Click "Save Verified Profile" to write the data to SQLite. Nothing is saved without your explicit confirmation.

### How CV Parsing Works

- **PDF files** are parsed using PyMuPDF (`fitz`). Scanned/image-only PDFs will return no text (OCR is not implemented).
- **DOCX files** are parsed using python-docx, including text from paragraphs and tables.
- Unsupported file extensions are rejected with a clear error.
- Empty documents are detected and reported.

### Data Flow

1. CV file → `cv_parser.extract_text()` → raw text string
2. Raw text → `profile_extractor.extract_profile()` → best-effort structured fields
3. User reviews and edits fields in the Streamlit UI
4. User clicks Save → `profile_manager.save_complete_profile()` → SQLite database
5. (Optional) `excel_exporter.sync_candidate_profile_to_excel()` → Candidate Profile worksheet

### Database Tables Used

All Phase 2 data uses tables created in the Foundation Phase:

| Table | Purpose |
|-------|---------|
| candidate_profile | Core profile (name, email, phone, location, summary) |
| candidate_skills | Skills with proficiency levels |
| candidate_education | Education history |
| candidate_experience | Work experience history |

No schema changes were required. Foreign keys are enforced, and all writes use parameterized SQL within transactions.

## License

Personal use. No license specified.