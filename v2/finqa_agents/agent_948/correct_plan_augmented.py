import argparse
import os
import sqlite3

# ---------------------------------------------------------------------------
# Before using any tools we must guarantee that the **augmented** database
# exists *with* the correct schema (segments / categories / net_revenues).
# In many evaluation pipelines the generator script is **not** invoked prior
# to running `correct_plan_augmented.py`, which caused the previous crash.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import (
    reset_schema,
    create_schema,
    populate_core_data,
)

DB_PATH = "synthetic_finance.db"


def ensure_augmented_db():
    """Create / overwrite the augmented DB so that subsequent tool calls work."""
    # If the DB file does not exist (first run) we still create it.  If it does
    # exist we *re-create* the augmented schema so that we are in a known state
    # and, importantly, the `segments` table is present (it was missing in the
    # *minimal* DB from step-2).
    conn = sqlite3.connect(DB_PATH)
    try:
        reset_schema(conn)
        create_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Import augmented tools *after* the DB is guaranteed to exist.  The tools open
# read-only connections; therefore they will see the freshly-built database.
# ---------------------------------------------------------------------------

def build_answer() -> str:
    from tools_augmented import (
        list_segments,
        list_revenue_categories,
        list_regions,
        get_net_revenue,
        sum_numbers,
        compute_percentage,
    )

    # 1️⃣  Identify the segment that stores investing & lending revenues
    segments = list_segments()
    if not segments:
        raise RuntimeError("No business segments found in DB – generation step failed.")
    segment = segments[0]  # Only one segment in this synthetic dataset

    # 2️⃣  Verify that the needed categories are present inside that segment
    categories = list_revenue_categories(segment)
    equity_cat = "equity_securities_excl_icbc"
    total_cat = "total_net_revenues"
    if equity_cat not in categories or total_cat not in categories:
        raise RuntimeError("Required revenue categories missing from DB")

    target_year = 2011

    # 3️⃣  Fetch per-region figures then aggregate
    regions = list_regions()
    equity_values = [get_net_revenue(equity_cat, target_year, r) for r in regions]
    total_values = [get_net_revenue(total_cat, target_year, r) for r in regions]

    equity_global = sum_numbers(equity_values)
    total_global = sum_numbers(total_values)

    # 4️⃣  Compute final percentage
    return compute_percentage(equity_global, total_global)


def main():
    parser = argparse.ArgumentParser(description="Compute the answer using augmented tools")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Make sure the augmented DB is present & correctly populated
    ensure_augmented_db()

    # Derive the answer
    answer = build_answer()

    # Persist
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
