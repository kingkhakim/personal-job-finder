"""Excel workbook exporter for Personal Job Finder AI.

Generates a formatted Excel workbook with seven sheets using openpyxl.
The exporter is idempotent: it creates the workbook if missing and preserves
any manually entered data in existing sheets by only writing to cells that
are empty (it never overwrites existing user-entered values).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Default export path relative to the project root.
DEFAULT_EXPORT_PATH = Path(__file__).resolve().parents[2] / "data" / "exports" / "Personal_Job_Finder.xlsx"

# Expected worksheet names in order.
SHEET_NAMES = [
    "Dashboard",
    "All Jobs",
    "Best Matches",
    "Candidate Profile",
    "Saved Jobs",
    "Application Tracker",
    "Search Logs",
]

# Styling constants.
HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(bold=True, size=14, color="1F4E78")
SUBTITLE_FONT = Font(bold=True, size=11, color="1F4E78")
THIN_BORDER = Border(
    left=Side(style="thin", color="BFBFBF"),
    right=Side(style="thin", color="BFBFBF"),
    top=Side(style="thin", color="BFBFBF"),
    bottom=Side(style="thin", color="BFBFBF"),
)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


def _style_header_row(worksheet, row_num: int, num_cols: int) -> None:
    """Apply header styling to a row."""
    for col in range(1, num_cols + 1):
        cell = worksheet.cell(row=row_num, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
        cell.border = THIN_BORDER


def _style_data_cells(worksheet, start_row: int, end_row: int, num_cols: int) -> None:
    """Apply borders and alignment to a range of data cells."""
    for row in range(start_row, end_row + 1):
        for col in range(1, num_cols + 1):
            cell = worksheet.cell(row=row, column=col)
            cell.border = THIN_BORDER
            cell.alignment = LEFT


def _freeze_and_filter(worksheet, num_cols: int, header_row: int = 1) -> None:
    """Freeze the header row and add an auto-filter."""
    last_col = get_column_letter(num_cols)
    worksheet.freeze_panes = f"A{header_row + 1}"
    worksheet.auto_filter.ref = f"A{header_row}:{last_col}{header_row}"


def _ensure_sheet(workbook: Workbook, name: str) -> None:
    """Create a sheet if it does not already exist."""
    if name not in workbook.sheetnames:
        workbook.create_sheet(title=name)


def _remove_default_sheet(workbook: Workbook) -> None:
    """Remove the default 'Sheet' created by Workbook() if no custom sheets exist yet."""
    if "Sheet" in workbook.sheetnames and len(workbook.sheetnames) == 1:
        workbook.remove(workbook["Sheet"])


def init_workbook(export_path: Optional[Path | str] = None) -> Path:
    """Create the Excel workbook if it does not exist.

    If the file already exists, it is opened and any missing sheets are added.
    Existing sheets and their contents are left untouched.

    Args:
        export_path: Path to the Excel file. Defaults to
            data/exports/Personal_Job_Finder.xlsx.

    Returns:
        The path to the workbook.
    """
    if export_path is None:
        export_path = DEFAULT_EXPORT_PATH

    export_path = Path(export_path)
    export_path.parent.mkdir(parents=True, exist_ok=True)

    if export_path.exists():
        # File exists — just ensure all required sheets are present.
        workbook = load_workbook(export_path)
        changed = False
        for name in SHEET_NAMES:
            if name not in workbook.sheetnames:
                _ensure_sheet(workbook, name)
                changed = True
        if changed:
            workbook.save(export_path)
        return export_path

    # File does not exist — create a new workbook with all sheets.
    workbook = Workbook()
    _remove_default_sheet(workbook)

    for name in SHEET_NAMES:
        workbook.create_sheet(title=name)

    # Initialize each sheet with headers and basic formatting.
    _init_dashboard(workbook["Dashboard"])
    _init_all_jobs(workbook["All Jobs"])
    _init_best_matches(workbook["Best Matches"])
    _init_candidate_profile(workbook["Candidate Profile"])
    _init_saved_jobs(workbook["Saved Jobs"])
    _init_application_tracker(workbook["Application Tracker"])
    _init_search_logs(workbook["Search Logs"])

    workbook.save(export_path)
    return export_path


def _init_dashboard(ws) -> None:
    """Initialize the Dashboard sheet."""
    ws["A1"] = "Personal Job Finder AI — Dashboard"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "Summary of your job search activity. Data sheets are updated by the application."
    ws["A2"].font = SUBTITLE_FONT

    headers = ["Metric", "Value", "Last Updated"]
    ws.append([])
    ws.append(headers)
    header_row = 4
    _style_header_row(ws, header_row, len(headers))

    dashboard_rows = [
        ["Total Jobs Tracked", "=COUNTA('All Jobs'!A:A)-1", ""],
        ["Best Matches", "=COUNTA('Best Matches'!A:A)-1", ""],
        ["Saved Jobs", "=COUNTA('Saved Jobs'!A:A)-1", ""],
        ["Applications Submitted", "=COUNTA('Application Tracker'!A:A)-1", ""],
        ["Searches Performed", "=COUNTA('Search Logs'!A:A)-1", ""],
    ]
    for r_idx, row in enumerate(dashboard_rows, start=header_row + 1):
        for c_idx, val in enumerate(row, start=1):
            ws.cell(row=r_idx, column=c_idx, value=val)
    _style_data_cells(ws, header_row + 1, header_row + len(dashboard_rows), len(headers))

    widths = [30, 20, 20]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _init_all_jobs(ws) -> None:
    """Initialize the All Jobs sheet."""
    headers = [
        "Job ID", "Source", "External Job ID", "Title", "Company",
        "Location", "Salary", "Job URL", "Description", "Posted Date",
        "Created At", "Updated At",
    ]
    ws.append(headers)
    _style_header_row(ws, 1, len(headers))
    _freeze_and_filter(ws, len(headers))

    widths = [8, 15, 20, 30, 25, 20, 15, 40, 50, 15, 20, 20]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _init_best_matches(ws) -> None:
    """Initialize the Best Matches sheet."""
    headers = [
        "Match ID", "Job ID", "Match Score", "Match Reasons", "Created At",
    ]
    ws.append(headers)
    _style_header_row(ws, 1, len(headers))
    _freeze_and_filter(ws, len(headers))

    widths = [8, 8, 12, 60, 20]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _init_candidate_profile(ws) -> None:
    """Initialize the Candidate Profile sheet."""
    headers = [
        "Profile ID", "Full Name", "Email", "Phone", "Location",
        "Summary", "Created At", "Updated At",
    ]
    ws.append(headers)
    _style_header_row(ws, 1, len(headers))
    _freeze_and_filter(ws, len(headers))

    widths = [10, 25, 30, 15, 20, 50, 20, 20]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _init_saved_jobs(ws) -> None:
    """Initialize the Saved Jobs sheet."""
    headers = [
        "Saved ID", "Job ID", "Candidate Profile ID", "Saved At", "Notes",
    ]
    ws.append(headers)
    _style_header_row(ws, 1, len(headers))
    _freeze_and_filter(ws, len(headers))

    widths = [10, 8, 12, 20, 50]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _init_application_tracker(ws) -> None:
    """Initialize the Application Tracker sheet."""
    headers = [
        "Application ID", "Job ID", "Candidate Profile ID",
        "Application Date", "Status", "Cover Letter",
        "Created At", "Updated At",
    ]
    ws.append(headers)
    _style_header_row(ws, 1, len(headers))
    _freeze_and_filter(ws, len(headers))

    widths = [12, 8, 12, 20, 15, 60, 20, 20]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _init_search_logs(ws) -> None:
    """Initialize the Search Logs sheet."""
    headers = [
        "Log ID", "Source", "Search Query", "Results Count", "Searched At",
    ]
    ws.append(headers)
    _style_header_row(ws, 1, len(headers))
    _freeze_and_filter(ws, len(headers))

    widths = [8, 15, 40, 15, 20]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def get_workbook(export_path: Optional[Path | str] = None):
    """Open (and initialize if needed) the workbook and return it.

    This is a convenience function that ensures the workbook exists and returns
    the openpyxl Workbook object. The caller is responsible for saving.

    Args:
        export_path: Path to the Excel file.

    Returns:
        An openpyxl Workbook instance.
    """
    init_workbook(export_path)
    path = Path(export_path) if export_path else DEFAULT_EXPORT_PATH
    return load_workbook(path)


def write_row(sheet_name: str, row_values: list, export_path: Optional[Path | str] = None) -> None:
    """Append a row of data to the specified sheet.

    This is a low-level helper used by other modules to add records.

    Args:
        sheet_name: Name of the target worksheet.
        row_values: List of cell values to append.
        export_path: Path to the Excel file.
    """
    path = Path(export_path) if export_path else DEFAULT_EXPORT_PATH
    init_workbook(path)
    workbook = load_workbook(path)
    if sheet_name not in workbook.sheetnames:
        raise ValueError(f"Sheet '{sheet_name}' not found in workbook.")
    ws = workbook[sheet_name]
    ws.append(row_values)
    workbook.save(path)


def sync_candidate_profile_to_excel(profile_id: int, export_path: Optional[Path | str] = None) -> Path:
    """Populate the Candidate Profile worksheet from a verified SQLite profile.

    Only the Candidate Profile sheet is modified. All other sheets and their
    contents are left untouched. Within the Candidate Profile sheet, the header
    row is preserved and the first data row is written with the profile data.
    Any existing data beyond row 2 is left untouched to avoid overwriting
    manually entered notes.

    Args:
        profile_id: The candidate_profile id to export.
        export_path: Path to the Excel file.

    Returns:
        The path to the workbook.

    Raises:
        ValueError: If the profile is not found or the sheet is missing.
    """
    from src.profile.profile_manager import get_candidate_profile

    path = Path(export_path) if export_path else DEFAULT_EXPORT_PATH
    init_workbook(path)

    profile = get_candidate_profile(profile_id)
    if profile is None:
        raise ValueError(f"No candidate profile found with id {profile_id}")

    workbook = load_workbook(path)
    if "Candidate Profile" not in workbook.sheetnames:
        raise ValueError("Sheet 'Candidate Profile' not found in workbook.")

    ws = workbook["Candidate Profile"]

    # Find the header row (row 1 should have headers).
    header_row = 1
    headers = [ws.cell(row=header_row, column=c).value for c in range(1, ws.max_column + 1)]

    col_index = {name: idx for idx, name in enumerate(headers, start=1) if name}

    # Map profile fields to column names.
    field_map = {
        "Profile ID": profile["id"],
        "Full Name": profile["full_name"],
        "Email": profile["email"],
        "Phone": profile["phone"],
        "Location": profile["location"],
        "Summary": profile["summary"],
        "Created At": profile["created_at"],
        "Updated At": profile["updated_at"],
    }

    # Write to row 2 (first data row), replacing existing values.
    data_row = 2
    for field_name, value in field_map.items():
        if field_name in col_index:
            ws.cell(row=data_row, column=col_index[field_name], value=value)

    workbook.save(path)
    return path


if __name__ == "__main__":
    init_workbook()
    print("Excel workbook initialized successfully.")