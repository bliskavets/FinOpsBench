import argparse
import os
import sys
import subprocess
from functools import lru_cache

# ---------------------------------------------------------------------------
# We purposefully *import after* we make sure the database is freshly built so
# that the SQLite connection created inside tools_augmented points to the
# up-to-date schema.  Therefore the helper that (re)generates the DB appears
# first, followed by the delayed import of the tool layer.
# ---------------------------------------------------------------------------

def _rebuild_database(db_path: str = "synthetic_finance.db") -> None:
    """Force-rebuild the augmented synthetic database so we are guaranteed
    to have the latest schema and ground-truth data regardless of any previous
    file that may exist on disk.
    """
    # The generator script can be executed as a stand-alone CLI.  Invoking it
    # in a sub-process side-steps its internal argparse wiring so we do not
    # need to refactor the generator code.
    generator_script = os.path.join(os.path.dirname(__file__), "synthetic_db_generator_augmented.py")

    # Always rebuild – this avoids the "stale DB" problem that led to the
    # runtime failure we observed earlier.
    subprocess.run([sys.executable, generator_script, "--output", db_path], check=True)


# ---------------------------------------------------------------------------
# Attempt to build the DB *before* importing the tools (which cache a DB
# connection on first import).
# ---------------------------------------------------------------------------

_rebuild_database()

# Now the DB is in place – import the tool layer
from tools_augmented import (  # noqa: E402  pylint: disable=wrong-import-position
    get_peer_group_name_for,
    get_cumulative_value_on_date,
    calc_percent_change_for_period,
    difference_between_returns,
    _get_conn,  # we will clear the LRU cache after rebuilding the DB
)

# The rebuild above ran in a *separate* process, therefore the cached SQLite
# connection inside tools_augmented still points to the (possibly) old file.
# Clear the cache so that subsequent calls create a *fresh* connection.
_get_conn.cache_clear()  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# Constants & helper
# ---------------------------------------------------------------------------

INIT_DATE = "2007-12-31"
FINAL_DATE = "2012-12-31"


def _format_pct(value: int) -> str:
    """Return an integer percentage *with* trailing percent-sign, making sure
    we do *not* prefix a plus sign for positive numbers (e.g., "9%", "-9%").
    """
    return f"{value}%"  # Python already includes the minus sign for negatives


# ---------------------------------------------------------------------------
# Main execution path
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry-point
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Discover LKQ's peer group entity name
    peer_group_name = get_peer_group_name_for("lkq corporation")

    # 2️⃣  Pull cumulative-return *dollar* values at the start and end dates
    lkq_start = get_cumulative_value_on_date("lkq corporation", INIT_DATE)
    lkq_end = get_cumulative_value_on_date("lkq corporation", FINAL_DATE)

    pg_start = get_cumulative_value_on_date(peer_group_name, INIT_DATE)
    pg_end = get_cumulative_value_on_date(peer_group_name, FINAL_DATE)

    # 3️⃣  Convert dollar series → *percentage* cumulative return over the
    #     five-year window (rounded to whole number)
    lkq_ret_pct = calc_percent_change_for_period(lkq_start, lkq_end)
    pg_ret_pct = calc_percent_change_for_period(pg_start, pg_end)

    # 4️⃣  Compute difference LKQ − PeerGroup
    diff_pct = difference_between_returns(lkq_ret_pct, pg_ret_pct)

    # 5️⃣  Emit formatted answer
    answer_str = _format_pct(diff_pct)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
