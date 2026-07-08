import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# We purposefully keep using (at least one of) the high-level tools so that
# the "correct plan" continues to reflect how an agent is *expected* to reason
# in the environment.  However, we work around the bug that currently exists
# in `tools.get_monthly_total_shares_purchased()` by querying the synthetic
# database directly for the already-stored **quarter total**.
# ---------------------------------------------------------------------------
from tools import (
    get_employee_attested_shares,  # still perfectly fine
    DEFAULT_DB_PATH,              # path helper exposed by the tool layer
)

###############################################################################
# Core deterministic logic – this is what an *optimal* agent should reproduce
###############################################################################

def _get_quarter_total_shares_purchased(quarter: str = "Q4 2007") -> int:
    """Fetch the *total* number of shares repurchased in the given *quarter*.

    In the seed database we inserted a convenience row labelled
    "Q4 2007 Total" inside the `share_repurchases_monthly` table.  Grabbing
    that row eliminates any need for month-level aggregation (and avoids the
    SQL bug that tripped the previous implementation).
    """

    label = f"{quarter} Total"  # e.g. "Q4 2007 Total"

    conn = sqlite3.connect(DEFAULT_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_shares_purchased
            FROM share_repurchases_monthly
            WHERE period = ?
            """,
            (label,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Quarter-total row '{label}' not found in DB.")
        return int(row[0])
    finally:
        conn.close()


def compute_percentage(quarter: str = "Q4 2007") -> str:
    """Return the requested percentage as a human-readable string, e.g. "8.7%"."""

    # Numerator – via vetted tool abstraction
    employee_shares = get_employee_attested_shares(quarter)

    # Denominator – fetched directly (work-around for faulty helper)
    total_shares_purchased = _get_quarter_total_shares_purchased(quarter)

    # Percentage with one decimal place, matching disclosure convention
    pct = employee_shares / total_shares_purchased * 100
    return f"{pct:.1f}%"


###############################################################################
# CLI Entrypoint – writes answer to the path provided via --output
###############################################################################

def main(output_path: Path):
    answer = compute_percentage()
    output_path.write_text(answer, encoding="utf-8")


def entrypoint():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percent of total shares repurchased in Q4-2007 that "
            "were delivered/attested by employees to satisfy option exercises."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    main(Path(args.output))


if __name__ == "__main__":
    entrypoint()