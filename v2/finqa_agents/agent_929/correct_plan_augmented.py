import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Local imports – our DB generator & high-level tools
# -----------------------------------------------------------------------------
from synthetic_db_generator_augmented import generate_database
from tools_augmented import (
    get_segment_id,
    get_metric_id,
    fetch_amount,
    compute_percentage,
    DB_PATH,  # path constant used by the tool layer
)

# -----------------------------------------------------------------------------
# Helper – make sure the SQLite file actually exists & contains the schema
# -----------------------------------------------------------------------------

def _ensure_database() -> None:
    """Create the augmented synthetic DB if it is missing or empty.

    When this script is executed *before* the DB-generator has been run, the
    tool layer would connect to an empty file which leads to runtime errors
    (tables not found / missing rows).  We defensively verify that the
    `segments` table exists and – if not – we call `generate_database` to build
    the full fixture.
    """

    db_path = Path(DB_PATH)

    # 1) If the file is absent, (re)create it straight away.
    if not db_path.exists():
        generate_database(str(db_path))
        return

    # 2) File is present – check that the required tables are there.
    try:
        with sqlite3.connect(str(db_path)) as conn:
            conn.execute("SELECT 1 FROM segments LIMIT 1;")
    except sqlite3.OperationalError:
        # Table does not exist → rebuild the DB from scratch.
        generate_database(str(db_path))


# -----------------------------------------------------------------------------
# Core logic – identical to the verbal reasoning laid out earlier
# -----------------------------------------------------------------------------

def solve_question() -> str:
    """Return the answer string (e.g., "56%") for the target question."""

    _ensure_database()  # make 100 % sure that the DB + data are ready

    # Human-readable parameters
    segment_name = "Institutional Client Services"
    metric_part_name = "fixed income currency and commodities client execution"
    metric_total_name = "total net revenues"
    year = 2014

    # Resolve names → surrogate IDs (two distinct tool calls)
    segment_id = get_segment_id(segment_name)
    metric_part_id = get_metric_id(metric_part_name)
    metric_total_id = get_metric_id(metric_total_name)

    # Retrieve raw amounts (in millions USD) via low-level fetch tool
    part_amount = fetch_amount(metric_part_id, segment_id, year)
    total_amount = fetch_amount(metric_total_id, segment_id, year)

    # Calculate & format result
    pct_value = compute_percentage(part_amount, total_amount)
    return f"{round(pct_value)}%"


# -----------------------------------------------------------------------------
# CLI entry-point – writes answer to --output path
# -----------------------------------------------------------------------------

def main(output_path: str) -> None:
    answer = solve_question()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the correct answer using the augmented tool-set."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    main(args.output)
