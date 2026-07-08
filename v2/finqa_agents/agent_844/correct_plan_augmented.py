import argparse
import os
import sqlite3
from typing import List

# Path configuration must be consistent across the whole env
_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# 1️⃣  SAFETY-NET: make sure the *augmented* DB schema is present
# ---------------------------------------------------------------------------
# The evaluation runner may execute this script before (or instead of) running
# `synthetic_db_generator_augmented.py`.  In such a case the existing DB (if
# any) will follow the *minimal* schema created earlier in the pipeline, which
# does **not** include the crucial `channels` table.  We therefore detect this
# situation and (re)build the augmented DB on-the-fly so that the subsequent
# tool calls succeed.

def _db_needs_upgrade(path: str = _DB_PATH) -> bool:
    """Return True if the database either does not exist or lacks the
    augmented schema (identified by the presence of a `channels` table)."""

    if not os.path.exists(path):
        # No DB at all → must build it.
        return True

    try:
        with sqlite3.connect(path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='channels';"
            )
            row = cur.fetchone()
            return row is None  # True → channels table missing → needs upgrade
    except sqlite3.DatabaseError:
        # Corrupted or incompatible file → safer to rebuild.
        return True


def _ensure_augmented_database():
    """Build the augmented DB if it is missing or outdated."""

    if _db_needs_upgrade(_DB_PATH):
        # Lazy import to avoid an *unnecessary* dependency if the DB is fine.
        import synthetic_db_generator_augmented as db_builder

        # The builder removes any pre-existing file, so we simply call it.
        db_builder.build_database(_DB_PATH)


# Perform the check *before* importing the tool layer – that layer expects the
# augmented schema to be there.
_ensure_augmented_database()

# ---------------------------------------------------------------------------
# 2️⃣  BUSINESS LOGIC – reuse the atomic tools to solve the task
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_channel_id,
    get_years_with_total_volume,
    get_channel_volume,
    get_total_volume,
    compute_ratio,
    compute_average,
)


def solve_average_hub_percentage(start_year: int, end_year: int) -> float:
    """Compute the average percentage of trading routed through hubs
    for all years in the inclusive range *start_year … end_year* using the
    augmented toolset.
    """

    # Step 1 – find the internal ID for the "hub" channel.
    hub_channel_id: int = get_channel_id("hub")

    # Step 2 – list the years that actually have total-volume data.
    years: List[int] = get_years_with_total_volume(start_year, end_year)
    if not years:
        raise RuntimeError("No yearly data found in the specified range.")

    # Step 3 – compute the yearly percentages.
    yearly_percentages: List[float] = []
    for year in years:
        hub_volume = get_channel_volume(year, hub_channel_id)
        total_volume = get_total_volume(year)
        pct = compute_ratio(hub_volume, total_volume, as_percent=True)
        yearly_percentages.append(pct)

    # Step 4 – average them.
    return compute_average(yearly_percentages)


# ---------------------------------------------------------------------------
# 3️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the average percent of trading through telecommunication hubs for 2008–2010 using the augmented toolset, rebuilding the DB if necessary.",
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    average_pct = solve_average_hub_percentage(2008, 2010)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(f"{average_pct}")


if __name__ == "__main__":
    main()
