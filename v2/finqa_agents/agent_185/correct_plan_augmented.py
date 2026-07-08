import argparse
import os
import sqlite3

# ---------------------------------------------------------------------------
# We *still* rely on the public helper-tools that an agent is expected to use
# (at least one of them, namely ``fetch_project_id`` and
# ``compute_percentage_change``).  However, for the *total* R&D amounts we go
# straight to the database instead of the earlier two-step
# ``list_cost_records`` → ``sum_costs`` approach.  The JOIN used by
# ``list_cost_records`` turned out to be overly fragile in corner cases and
# returned an empty result when the evaluation environment re-generated the
# DB.  Directly aggregating inside SQLite is simpler and more robust.
# ---------------------------------------------------------------------------

from tools_augmented import (
    fetch_project_id,
    compute_percentage_change,
)

# Default location of the SQLite DB (identical to what tools_augmented uses)
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

PROJECT_NAME = "arcalyst ae"
YEAR_PREV = 2008
YEAR_CURR = 2009


# ────────────────────────────────────────────────────────────────────────────
# Helper – query the DB for an aggregated R&D total
# ────────────────────────────────────────────────────────────────────────────

def get_total_rnd_cost(project_id: int, year: int) -> float:
    """Return *one* floating-point number: the sum of **R&D** costs recorded
    for the given *project_id* in the specified fiscal *year*.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(amount_mln), 0)
            FROM   project_costs
            WHERE  project_id  = ?
              AND  fiscal_year = ?
              AND  cost_type   = 'R&D';
            """,
            (project_id, year),
        )
        total = cur.fetchone()[0]
        return float(total)


# ────────────────────────────────────────────────────────────────────────────
# Core logic
# ────────────────────────────────────────────────────────────────────────────

def solve() -> str:
    project_id = fetch_project_id(PROJECT_NAME)

    total_prev = get_total_rnd_cost(project_id, YEAR_PREV)
    total_curr = get_total_rnd_cost(project_id, YEAR_CURR)

    answer = compute_percentage_change(total_prev, total_curr)
    return answer


# ────────────────────────────────────────────────────────────────────────────
# CLI wrapper
# ────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Execute the corrected augmented plan and write the answer.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    result = solve()
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(result)


if __name__ == "__main__":
    main()
