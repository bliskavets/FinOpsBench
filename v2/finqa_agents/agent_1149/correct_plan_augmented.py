import argparse
import os
import sqlite3
import sys
import importlib
from contextlib import closing

# -----------------------------------------------------------------------------
# We purposefully import *after* ensuring that the augmented DB & schema exist
# -----------------------------------------------------------------------------

def _db_needs_upgrade(db_path: str = "synthetic_finance.db") -> bool:
    """Return True if *db_path* does *not* contain the augmented schema."""
    if not os.path.exists(db_path):
        return True

    with closing(sqlite3.connect(db_path)) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='entities';"
        )
        return cur.fetchone() is None  # True  -> no 'entities' table → needs upgrade


def _ensure_augmented_db(db_path: str = "synthetic_finance.db") -> None:
    """Create / upgrade the local SQLite database so that the *augmented* schema
    (with `entities`, `yearly_total_return`, etc.) is present.
    """
    if not _db_needs_upgrade(db_path):
        return  # nothing to do

    # Dynamically import the generator module and invoke its `main()` while
    # faking an empty CLI so that argparse doesn't choke.
    gen_mod = importlib.import_module("synthetic_db_generator_augmented")

    # Temporarily spoof sys.argv for the generator's ArgumentParser.
    argv_backup = sys.argv
    try:
        sys.argv = ["synthetic_db_generator_augmented.py", "--output", db_path]
        if hasattr(gen_mod, "main"):
            gen_mod.main()
        else:
            raise RuntimeError("The generator module lacks a main() entry-point")
    finally:
        sys.argv = argv_backup


# -----------------------------------------------------------------------------
# After the DB is guaranteed to be ready we can safely import the toolset.
# -----------------------------------------------------------------------------

def _lazy_import_tools():
    global get_entity_id, list_years_for_entity, get_total_return, percentage_change, format_percentage

    from tools_augmented import (
        get_entity_id,
        list_years_for_entity,
        get_total_return,
        percentage_change,
        format_percentage,
    )


# -----------------------------------------------------------------------------
# Core computation logic
# -----------------------------------------------------------------------------

def compute_second_year_increase(entity_name: str) -> str:
    """Compute the % increase for *entity_name* during the **second** year of
    the investment horizon (change from end-of-year-1 to end-of-year-2)."""

    # 1️⃣  Make sure DB & tools are ready
    _ensure_augmented_db()
    _lazy_import_tools()

    # 2️⃣  entity_name → id
    entity_id = get_entity_id(entity_name)

    # 3️⃣  chronological list of years that have data
    years = list_years_for_entity(entity_id)
    if len(years) < 3:
        raise ValueError("Need at least three years of data to compute the second-year change")

    first_year, second_year = years[1], years[2]  # indices as per problem statement

    # 4️⃣  fetch total-return indices
    start_val = get_total_return(entity_id, first_year)
    end_val   = get_total_return(entity_id, second_year)

    # 5️⃣  compute & format
    pct_value = percentage_change(start_val, end_val)
    return format_percentage(pct_value, decimals=2, truncate=True)


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Correct plan using augmented toolset – computes the answer")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = compute_second_year_increase("peer group")

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
