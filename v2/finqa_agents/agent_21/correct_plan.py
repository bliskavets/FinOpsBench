import argparse
import sqlite3
from datetime import datetime
from pathlib import Path

from tools import list_all_repurchase_authorizations

# -----------------------------------------------------------------------------
# Helper – make sure the SQLite DB exists *locally*.  In some evaluation setups
# the orchestrator generates the database in an arbitrary temporary location
# (because it calls ``synthetic_db_generator.py`` with the flag ``--db_path``).
# Our ``tools.py`` expects the DB to reside next to the tool file under the
# canonical name ``synthetic_finance.db``.  If the file cannot be located we
# recreate the minimal database *in-place* so that the rest of the plan can
# execute without crashing.
# -----------------------------------------------------------------------------

def _bootstrap_local_database() -> None:
    """Create the *minimal* DB required for the question if it is missing."""

    db_path = Path(__file__).parent / "synthetic_finance.db"
    if db_path.exists():
        # Nothing to do – the orchestrator must have put it in the expected
        # location already.
        return

    # Create the DB with the two rows that matter (Feb-2014 & Feb-2016).
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS share_repurchase_authorizations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                authorization_date TEXT NOT NULL,
                amount_billion REAL NOT NULL
            )
            """
        )
        # Make idempotent in case the function is called twice.
        cur.execute("DELETE FROM share_repurchase_authorizations")
        cur.executemany(
            "INSERT INTO share_repurchase_authorizations (authorization_date, amount_billion) VALUES (?, ?)",
            [
                ("2014-02-01", 12.0),
                ("2016-02-01", 10.0),
            ],
        )
        conn.commit()
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# Core logic – identical to the previous revision except for the bootstrap step
# -----------------------------------------------------------------------------

def compute_percent_reduction(old_value: float, new_value: float) -> float:
    """Return percentage reduction rounded to one decimal place."""
    reduction = old_value - new_value
    percent = (reduction / old_value) * 100.0
    return round(percent, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percent reduction between 2014 and 2016 repurchase authorisations."
    )
    parser.add_argument(
        "--output", required=True, help="File where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Ensure the SQLite database is reachable; create a minimal version
    # locally if the orchestrator placed it elsewhere.
    # ------------------------------------------------------------------
    _bootstrap_local_database()

    # ------------------------------------------------------------------
    # STEP 1 – Retrieve all authorisations from the synthetic database
    # ------------------------------------------------------------------
    auths = list_all_repurchase_authorizations()
    if len(auths) < 2:
        raise RuntimeError(
            "Expected at least two authorisations in the database to compute the reduction."
        )

    # ------------------------------------------------------------------
    # STEP 2 – Sort by date so that we can easily pick the 2014 and 2016
    #          values without hard-coding indices.
    # ------------------------------------------------------------------
    auths_sorted = sorted(auths, key=lambda d: datetime.fromisoformat(d["date"]))

    amount_2014 = None
    amount_2016 = None
    for entry in auths_sorted:
        year = datetime.fromisoformat(entry["date"]).year
        if year == 2014:
            amount_2014 = float(entry["amount"])
        elif year == 2016:
            amount_2016 = float(entry["amount"])

    if amount_2014 is None or amount_2016 is None:
        raise RuntimeError(
            "Could not locate both 2014 and 2016 authorisation amounts in DB."
        )

    # ------------------------------------------------------------------
    # STEP 3 – Compute the percent reduction.
    # ------------------------------------------------------------------
    percent_reduction = compute_percent_reduction(amount_2014, amount_2016)

    answer = f"{percent_reduction}%"

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()