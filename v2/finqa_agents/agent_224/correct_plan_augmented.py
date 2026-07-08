import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure the *augmented* database schema is present before we import the tools
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")


def _ensure_augmented_database():
    """Create / upgrade the SQLite file so that augmented tables exist.

    When the evaluation harness runs multiple generators sequentially the basic
    generator might have overwritten the DB, leaving us with a file that lacks
    the augmented tables (share_classes, authorised_shares, …).  We therefore
    inspect the current file and, if the crucial table `share_classes` is
    missing, invoke `build_database` from `synthetic_db_generator_augmented` to
    (re-)create the proper schema and data.
    """

    # Deferred import to avoid an unnecessary dependency unless we really need
    # to rebuild the DB.
    from synthetic_db_generator_augmented import build_database

    rebuild_required = False
    if not DB_PATH.exists():
        rebuild_required = True
    else:
        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='share_classes';"
            )
            rebuild_required = cur.fetchone() is None
        finally:
            conn.close()

    if rebuild_required:
        build_database(DB_PATH)


# ---------------------------------------------------------------------------
# After the DB is guaranteed to be correct, we can safely import the tools.
# ---------------------------------------------------------------------------
_ensure_augmented_database()

from tools_augmented import (
    get_share_class_id_by_name,
    get_authorized_shares,
    get_treasury_activity_shares,
)

###############################################################################
# Helper utilities
###############################################################################

def compute_percentage(part: int, whole: int, decimals: int = 1) -> float:
    """Return (part / whole * 100) rounded to the requested precision."""
    if whole == 0:
        raise ValueError("Cannot divide by zero – `whole` is 0.")
    return round(part / whole * 100, decimals)


###############################################################################
# Main correct plan – uses *only* the exposed tools (no direct SQL)
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="File where the answer will be written",
    )
    args = parser.parse_args()

    fiscal_year = 2011

    # 1️⃣  Resolve the share-class ID for "common".
    share_class_name = "common"
    share_class_id = get_share_class_id_by_name(share_class_name)
    if share_class_id is None:
        raise RuntimeError(f"Share-class '{share_class_name}' not present in DB")

    # 2️⃣  Fetch the authorised-shares figure (equity-compensation category).
    authorised_category = "equity_compensation_future_issuance"
    total_authorised_shares = get_authorized_shares(
        fiscal_year=fiscal_year,
        share_class_id=share_class_id,
        category=authorised_category,
    )
    if total_authorised_shares is None:
        raise RuntimeError("Authorised-shares record not found for the required parameters")

    # 3️⃣  Fetch shares issued from treasury via stock-option exercises.
    activity_type = "stock_option_exercise"
    treasury_issued_shares = get_treasury_activity_shares(
        fiscal_year=fiscal_year,
        share_class_id=share_class_id,
        activity_type=activity_type,
    )
    if treasury_issued_shares is None:
        raise RuntimeError("Treasury-activity record missing for the requested filters")

    # 4️⃣  Compute percentage and format answer.
    percentage = compute_percentage(treasury_issued_shares, total_authorised_shares)
    answer = f"{percentage}%"

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
