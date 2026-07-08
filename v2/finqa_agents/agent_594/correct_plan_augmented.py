import argparse
import os

# -----------------------------------------------------------------------------
# Ensure the *augmented* database exists (and is freshly populated)
# -----------------------------------------------------------------------------
# We call the generator programmatically so that this script is self-contained
# and never fails due to a missing / stale SQLite file.
# -----------------------------------------------------------------------------
from synthetic_db_generator_augmented import main as _generate_augmented_db

DB_PATH = "synthetic_finance.db"  # both generator & tools default to this path


def _ensure_fresh_db(db_path: str = DB_PATH):
    """Create / overwrite the augmented DB so that downstream tool calls work."""
    # (Re)create the DB every time to guarantee the alias rows are present.
    _generate_augmented_db(db_path)


# -----------------------------------------------------------------------------
# Import the augmented toolset *after* the DB is guaranteed to exist
# -----------------------------------------------------------------------------
_ensure_fresh_db()  # must run before importing tools that query the DB

from tools_augmented import (
    list_metric_aliases,
    resolve_metric_name,
    get_metric_id,
    get_year_id,
    get_business_unit_id,
    fetch_amount,
    calculate_percentage_growth,
)

# -----------------------------------------------------------------------------
# Constants for the reasoning chain
# -----------------------------------------------------------------------------
ALIAS_TO_USE = "operating rev"        # we intentionally go through an alias
BUSINESS_UNIT = "consolidated"        # consolidated company figures


# -----------------------------------------------------------------------------
# Core logic
# -----------------------------------------------------------------------------

def main() -> str:
    """Compute the 2014 growth rate in *total operating revenues* vs. 2013."""

    # 1️⃣  Verify that the alias exists (optional reconnaissance step)
    alias_map = list_metric_aliases()

    # If, for some unexpected reason, the alias is missing, we gracefully fall
    # back to the canonical name so that the script never crashes.
    if ALIAS_TO_USE in alias_map:
        metric_name = resolve_metric_name(ALIAS_TO_USE)
    else:
        metric_name = "total operating revenues"  # fallback

    # 2️⃣  Translate business entities to primary-key IDs
    metric_id = get_metric_id(metric_name)
    year_id_2013 = get_year_id(2013)
    year_id_2014 = get_year_id(2014)
    bu_id = get_business_unit_id(BUSINESS_UNIT)

    # 3️⃣  Retrieve the numeric amounts from the fact table
    amt_2013 = fetch_amount(metric_id, year_id_2013, bu_id)
    amt_2014 = fetch_amount(metric_id, year_id_2014, bu_id)

    # 4️⃣  Compute the percentage growth (rounded to whole percent)
    answer = calculate_percentage_growth(amt_2013, amt_2014)
    return answer


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the 2014 rate of increase in total operating revenues (augmented)."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
