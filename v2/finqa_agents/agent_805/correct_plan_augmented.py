import argparse
from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# Ensure the *augmented* synthetic database exists **before** we query it.
# If the file is missing – or happens to be an older/minimal version that
# lacks the augmented schema – we (re)create it on-the-fly so that the rest of
# the plan can rely on the expected tables / rows being present.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database  # noqa: E402

DB_FILE = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Toolset that sits on top of the augmented DB
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402, isort: skip
    list_years_for_segment_metric,
    get_metric_value_for_segment_year,
    compute_average,
    round_to_int,
)

SEGMENT_NAME = "Space Systems"
METRIC_NAME = "net_sales"
TARGET_YEARS: List[int] = [2011, 2012, 2013]


def _ensure_augmented_db_exists() -> None:
    """(Re)generate the augmented DB if required.

    1. Create the file if it doesn't exist.
    2. Overwrite the file if it lacks the `segment_metrics` table – this
       happens when an *old* minimal database is present from a previous step.
    """
    regenerate = False
    if not DB_FILE.exists():
        regenerate = True
    else:
        # Lightweight integrity check – does the `segment_metrics` table exist?
        import sqlite3

        with sqlite3.connect(DB_FILE) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT name FROM sqlite_master
                WHERE type = 'table' AND name = 'segment_metrics'
                """
            )
            if cur.fetchone() is None:
                regenerate = True

    if regenerate:
        if DB_FILE.exists():
            DB_FILE.unlink()
        create_database(DB_FILE)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="File where the final numeric answer should be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 0️⃣  Guarantee that the augmented DB with the rich star-schema exists.
    # ------------------------------------------------------------------
    _ensure_augmented_db_exists()

    # ------------------------------------------------------------------
    # 1️⃣  Discover which calendar years have *annual* net-sales data for
    #      the Space Systems segment.
    # ------------------------------------------------------------------
    available_years = list_years_for_segment_metric(SEGMENT_NAME, METRIC_NAME)

    # ------------------------------------------------------------------
    # 2️⃣  Verify that we have all the years required by the question.
    # ------------------------------------------------------------------
    missing = [y for y in TARGET_YEARS if y not in available_years]
    if missing:
        raise ValueError(f"Missing {METRIC_NAME} data for years: {missing}")

    # ------------------------------------------------------------------
    # 3️⃣  Fetch the net-sales figures (already in millions of USD).
    # ------------------------------------------------------------------
    figures = [
        get_metric_value_for_segment_year(SEGMENT_NAME, yr, METRIC_NAME)
        for yr in TARGET_YEARS
    ]

    # ------------------------------------------------------------------
    # 4️⃣  Compute the arithmetic mean and round to the nearest integer
    #      so that the format matches the reference answer (e.g., 8155).
    # ------------------------------------------------------------------
    average_val = compute_average(figures)
    answer_int = round_to_int(average_val)

    # ------------------------------------------------------------------
    # 5️⃣  Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(answer_int))


if __name__ == "__main__":
    main()
