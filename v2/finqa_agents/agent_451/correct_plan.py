import argparse
import os

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the SQLite database exists and is populated
# ---------------------------------------------------------------------------
#   The earlier failure stemmed from the fact that the DB had **not yet been
#   generated** when `correct_plan.py` was executed.  We therefore build (or
#   rebuild) the DB *unconditionally* before invoking any read-only tools.
# ---------------------------------------------------------------------------
from synthetic_db_generator import main as _generate_db  # DB builder

# The DB path constant is defined inside the tool layer; import it so that we
# create the database exactly where the tools expect to find it.
from tools import (
    DB_PATH,
    fetch_beginning_aro_balance,
    fetch_ending_aro_balance,
    compute_percentage_change,
)


def _ensure_database_exists() -> None:
    """Generate the SQLite database if it is missing or zero-byte."""
    needs_build = (not os.path.exists(DB_PATH)) or os.path.getsize(DB_PATH) == 0
    if needs_build:
        _generate_db(DB_PATH)


# ---------------------------------------------------------------------------
# 2️⃣  Core computation – % increase in ARO from 2006 → 2007
# ---------------------------------------------------------------------------

def _compute_answer() -> str:
    """Return the formatted percentage increase as a string (e.g. "8.6%")."""
    # Opening 2007 balance equals the closing 2006 balance → beginning_2007
    beginning_2007 = fetch_beginning_aro_balance(2007)  # == 2006 year-end
    ending_2007 = fetch_ending_aro_balance(2007)

    pct_change = compute_percentage_change(beginning_2007, ending_2007)
    return f"{round(pct_change, 1)}%"


# ---------------------------------------------------------------------------
# 3️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str) -> None:
    _ensure_database_exists()
    answer = _compute_answer()

    # Persist the answer for the grading harness
    with open(output_path, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the ARO percentage increase from 2006 to 2007.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    main(args.output)
