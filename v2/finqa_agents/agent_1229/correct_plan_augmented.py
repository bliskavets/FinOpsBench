import argparse
import os
import sqlite3

# Step 0️⃣ – Make sure the *augmented* database schema is present.
#         If the DB is missing or still in its old (simple) form, we
#         create / overwrite it with the rich schema that the augmented
#         tool-layer expects.
from synthetic_db_generator_augmented import create_augmented_db

# Domain tools that rely on the augmented schema
from tools_augmented import (
    get_route_miles,
    list_core_categories,
    get_category_id,
    sum_miles_for_categories,
    compute_percentage,
)

_DB_PATH = "synthetic_finance.db"  # all helpers default to this path


def _ensure_augmented_db(path: str = _DB_PATH) -> None:
    """Create the *augmented* DB if it does not yet exist **or** if the file
    on disk still has the *legacy* one-table schema created by the non-augmented
    generator.  We detect the legacy schema by probing for the *categories*
    table that only exists in the new design.
    """
    needs_regen = False

    if not os.path.exists(path):
        needs_regen = True
    else:
        # Check whether the critical reference table exists
        try:
            conn = sqlite3.connect(path)
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='categories';")
            row = cur.fetchone()
            conn.close()
            if row is None:  # categories table absent → legacy schema
                needs_regen = True
        except sqlite3.DatabaseError:
            # File exists but is not a valid SQLite DB → rebuild
            needs_regen = True

    if needs_regen:
        create_augmented_db(path)


def _get_total_track_miles(year: int) -> int:
    """Re-construct *total track miles* for *year* by summing the officially
    disclosed *core* categories.
    """
    core_names = list_core_categories()
    core_ids = [get_category_id(name) for name in core_names]
    return sum_miles_for_categories(year, core_ids)


def main() -> str:
    """Return the percent of 2013 *route miles* to *total track miles*."""

    # Ensure database is ready *before* the first tool call.
    _ensure_augmented_db()

    year = 2013
    route_miles = get_route_miles(year)
    total_miles = _get_total_track_miles(year)

    answer = compute_percentage(route_miles, total_miles, decimals=1)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
