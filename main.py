"""Personal Job Finder AI — Initialization Script.

Initializes the SQLite database and Excel workbook, then prints clear
success messages. Handles errors gracefully.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure the project root is on the path so `src` can be imported.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.storage.database import init_database, DEFAULT_DB_PATH  # noqa: E402
from src.export.excel_exporter import init_workbook, DEFAULT_EXPORT_PATH  # noqa: E402


def main() -> int:
    """Run the foundation initialization.

    Returns:
        0 on success, 1 on failure.
    """
    print("=" * 60)
    print("Personal Job Finder AI — Foundation Initialization")
    print("=" * 60)

    # 1. Initialize the database.
    print(f"\n[1/2] Initializing SQLite database at: {DEFAULT_DB_PATH}")
    try:
        init_database()
        print(f"    [OK] Database initialized successfully.")
    except Exception as exc:  # noqa: BLE001
        print(f"    [FAIL] Failed to initialize database: {exc}")
        return 1

    # 2. Initialize the Excel workbook.
    print(f"\n[2/2] Initializing Excel workbook at: {DEFAULT_EXPORT_PATH}")
    try:
        init_workbook()
        print(f"    [OK] Excel workbook initialized successfully.")
    except Exception as exc:  # noqa: BLE001
        print(f"    [FAIL] Failed to initialize Excel workbook: {exc}")
        return 1

    print("\n" + "=" * 60)
    print("Initialization complete! You can now start using the application.")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())