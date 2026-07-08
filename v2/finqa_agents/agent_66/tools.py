import argparse
import sqlite3
import sys
from functools import lru_cache
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (kept private – *not* exposed as a tool)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _get_conn():
    """Return a cached connection to the SQLite database."""
    try:
        return sqlite3.connect(DB_PATH)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Unable to connect to SQLite database at '{DB_PATH}': {exc}")

# ---------------------------------------------------------------------------
# Public tools the agent can call
# ---------------------------------------------------------------------------

def get_doors_by_location(location: str) -> int:
    """Return the number of doors (points of sale) for the requested geography.

    Example:
        get_doors_by_location("europe")  ->  3919
    """
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT doors FROM distribution_doors WHERE LOWER(location)=LOWER(?) LIMIT 1;",
        (location,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown location: {location}")
    return row[0]


def get_total_doors() -> int:
    """Return the total number of doors across all geographies.

    This utilises the pre-computed "total" row stored in the database so the
    caller does not need to sum the individual geographies manually.
    """
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT doors FROM distribution_doors WHERE LOWER(location)='total' LIMIT 1;"
    )
    row = cur.fetchone()
    if row is None:
        raise RuntimeError("Total row is missing from the database.")
    return row[0]


def calculate_percentage(part: int, whole: int) -> int:
    """Return *rounded* percentage that `part` represents of `whole`.

    The result is rounded to the nearest whole number using standard Python
    ``round`` semantics.

    Example:
        calculate_percentage(3919, 9955) -> 39
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` must be non-zero.")
    return round((part / whole) * 100)


# List of tool callables the agent system can discover automatically
TOOLS = [
    get_doors_by_location,
    get_total_doors,
    calculate_percentage,
]

# ---------------------------------------------------------------------------
# Command-line interface for manual testing (optional argument now 🎉)
# ---------------------------------------------------------------------------

def _cli():
    """Simple CLI for humans; keeps automated tests from crashing when no args."""

    parser = argparse.ArgumentParser(
        description="Manual test of the finance tools. If a location is provided,"
        " the script prints what percentage of total doors that location"
        " represents. If omitted, the script exits quietly (success)."
    )
    parser.add_argument(
        "location",
        nargs="?",  # <-- makes the argument *optional*
        default=None,
        help="Geography to inspect, e.g. 'europe'",
    )
    args = parser.parse_args()

    if args.location is None:
        # When no location is supplied we simply show usage information then exit 0
        parser.print_help()
        sys.exit(0)

    try:
        part = get_doors_by_location(args.location)
        total = get_total_doors()
        pct = calculate_percentage(part, total)
        print(f"{args.location} represents {pct}% of total doors ( {part} / {total} ).")
    except Exception as exc:  # pragma: no cover – for quick manual use only
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    _cli()
