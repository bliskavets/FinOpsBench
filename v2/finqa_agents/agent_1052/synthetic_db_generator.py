import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Database Generator (STEP 2)
# ---------------------------------------------------------------------------
# This script builds a lightweight SQLite database that is sufficient to
# answer the question: "In 2014 what was the total amount of catastrophe
# reinsurance coverage the company obtained (in thousands)?".
#
# Schema (initial version):
#   collateralized_reinsurance_agreements
#       id                  INTEGER PRIMARY KEY
#       agreement_date      TEXT      -- ISO date string YYYY-MM-DD
#       coverage_thousand   INTEGER   -- coverage amount in thousands of USD
#       description         TEXT      -- free-text description
#       peril_types         TEXT      -- comma-separated list of covered perils
#       regions             TEXT      -- comma-separated list of covered regions
#
# NOTE:  Only the rows that are necessary for answering the question are
# created, but additional 2015 rows are inserted so that the agent has to
# filter by year rather than summing everything blindly.
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # always start with a clean slate

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE collateralized_reinsurance_agreements (
            id INTEGER PRIMARY KEY,
            agreement_date TEXT NOT NULL,
            coverage_thousand INTEGER NOT NULL,
            description TEXT,
            peril_types TEXT,
            regions TEXT
        )
        """
    )

    # Seed data -------------------------------------------------------------
    rows = [
        # 2014 agreements ----------------------------------------------------
        (1, "2014-04-24", 250_000, "First agreement covering named storms in SE USA.", "named storm", "southeast USA"),
        (2, "2014-04-24", 200_000, "Second agreement covering named storms & earthquakes in multiple regions.", "named storm, earthquake", "southeast, mid-atlantic, northeast, puerto rico, british columbia"),
        (3, "2014-11-18", 500_000, "Earthquake-only agreement for US, PR & Canada.", "earthquake", "united states, puerto rico, canada"),
        # 2015 agreements ----------------------------------------------------
        (4, "2015-12-01", 300_000, "First 2015 agreement covering named storms & earthquakes.", "named storm, earthquake", "united states, puerto rico, canada"),
        (5, "2015-12-01", 325_000, "Second 2015 agreement covering named storms & earthquakes.", "named storm, earthquake", "united states, puerto rico, canada"),
    ]

    cur.executemany(
        """
        INSERT INTO collateralized_reinsurance_agreements
            (id, agreement_date, coverage_thousand, description, peril_types, regions)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()