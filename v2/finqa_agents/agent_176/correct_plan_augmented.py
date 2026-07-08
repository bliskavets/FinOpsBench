import argparse
from pathlib import Path

# 1) Ensure the augmented SQLite DB is (re)built --------------------------------
#    We regenerate the DB at runtime so that this reference solution can be
#    executed in a clean environment without relying on an external step that
#    calls the generator first.  Re-creating the DB is idempotent because the
#    generator drops the existing tables before inserting fresh data.

from synthetic_db_generator_augmented import build_augmented_db

# Re-use the *same* path that the tool layer expects
from tools_augmented import (
    _DB_PATH,            # internal constant holding the db location
    get_yearly_expense,  # public tools that perform the required computations
    compute_difference,
    calculate_percentage,
)


def ensure_database():
    """Create the augmented SQLite database if it does not exist *or* is empty."""
    # If file does not exist OR its size is < 1 kB we rebuild – the latter case
    # covers situations where the file was silently created by SQLite but no
    # tables were populated (which leads to the earlier `Unknown category` bug).
    if (not _DB_PATH.exists()) or (_DB_PATH.stat().st_size < 1024):
        _DB_PATH.unlink(missing_ok=True)  # start from a clean slate
        build_augmented_db(str(_DB_PATH))


# ----------------------------------------------------------------------------
# Main reference solution (no LLM / agent logic involved)
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Make sure the DB with all categories is present
    ensure_database()

    # ------------------------------------------------------------------
    # Step-1 : fetch yearly totals for the specific line item and overall total
    # ------------------------------------------------------------------
    equip_2012 = get_yearly_expense("equipment and other rents", 2012)
    equip_2011 = get_yearly_expense("equipment and other rents", 2011)

    total_2012 = get_yearly_expense("total", 2012)
    total_2011 = get_yearly_expense("total", 2011)

    # ------------------------------------------------------------------
    # Step-2 : compute the dollar change for both series (Δ = 2012 − 2011)
    # ------------------------------------------------------------------
    equip_change = compute_difference(equip_2012, equip_2011)
    total_change = compute_difference(total_2012, total_2011)

    # ------------------------------------------------------------------
    # Step-3 : express the equipment change as a % of the total change
    # ------------------------------------------------------------------
    percent = calculate_percentage(equip_change, total_change)

    answer = f"{percent:.1f}%"  # one-decimal-place formatting per requirement

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()