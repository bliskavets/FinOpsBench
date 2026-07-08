import argparse
import sqlite3
import os

"""
Synthetic Database Generator (augmented version)
================================================

This augmented generator expands the minimal schema that was introduced in the
initial environment.  The goal is to make the information required to answer
our question a little harder to retrieve (it now sits behind an extra JOIN and
aggregation step) while **still** keeping the ground-truth answer identical
(−1 693).

Schema
------
1. investments
   • investment_id        INTEGER  PRIMARY KEY
   • name                 TEXT     — arbitrary label
   • security_liquidity   TEXT     – «non_publicly_traded» / «publicly_traded»
   • accounting_method    TEXT     – «cost» / «fair_value» / …

2. investment_positions
   • investment_id        INTEGER  FOREIGN KEY → investments(investment_id)
   • fiscal_year          INTEGER
   • closing_amount_thousands  INTEGER  – carrying amount at FY end
   PRIMARY KEY (investment_id, fiscal_year)

   The carrying amounts for the two cost-method, non-public investments are
   split across *two* rows (investment_id 1 & 2).  Their combined totals equal
   the figures that appeared in the narrative ($7 585 for 2009 and $9 278 for
   2008).  A few distracting investments are also inserted.

3. annual_impairments   [not strictly needed, but adds noise]
   • impairment_id       INTEGER PRIMARY KEY
   • investment_id       INTEGER  FOREIGN KEY → investments(investment_id)
   • fiscal_year         INTEGER
   • charge_thousands    INTEGER

Only the «investments» and «investment_positions» tables are essential for
solving the task; the third table is there to lure naïve agents onto possible
false trails.
"""

# ---------------------------------------------------------------------------
# Data specification
# ---------------------------------------------------------------------------

def _base_dataset():
    """Return lists of records for the different tables."""

    # Table: investments
    investments = [
        # The two *relevant* investments (cost-method, non-public)
        (1, "Alpha Minority Stake", "non_publicly_traded", "cost"),
        (2, "Beta Minority Stake", "non_publicly_traded", "cost"),
        # Distractors
        (3, "Gamma Preferred Equity", "publicly_traded", "cost"),
        (4, "Delta Convertible Note", "non_publicly_traded", "fair_value"),
    ]

    # Table: investment_positions
    #  → amounts are expressed in *thousands* USD
    positions = [
        # ---------- RELEVANT (cost-method, non-public) ----------
        # FY 2008 totals   4 000  +  5 278  =  9 278
        # FY 2009 totals   3 500  +  4 085  =  7 585
        (1, 2008, 4000),
        (1, 2009, 3500),
        (2, 2008, 5278),
        (2, 2009, 4085),

        # ---------- DISTRACTORS -------------------------------
        # A publicly-traded cost-method investment
        (3, 2008, 2000),
        (3, 2009, 2500),
        (3, 2010, 2600),

        # A fair-value non-public investment (irrelevant)
        (4, 2008, 1000),
        (4, 2009, 900),
    ]

    # Table: annual_impairments (just noise)
    impairments = [
        (1, 1, 2009, 200),  # random small impairment on Alpha in 2009
        (2, 2, 2009, 150),
        (3, 3, 2008, 50),
    ]

    return investments, positions, impairments

# ---------------------------------------------------------------------------
# Generator logic
# ---------------------------------------------------------------------------

def generate_db(db_path: str):
    # If a previous DB exists, remove it to ensure repeatability.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------ schema --------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE investments (
            investment_id      INTEGER PRIMARY KEY,
            name               TEXT NOT NULL,
            security_liquidity TEXT NOT NULL,
            accounting_method  TEXT NOT NULL
        );

        CREATE TABLE investment_positions (
            investment_id             INTEGER NOT NULL,
            fiscal_year               INTEGER NOT NULL,
            closing_amount_thousands  INTEGER NOT NULL,
            PRIMARY KEY (investment_id, fiscal_year),
            FOREIGN KEY (investment_id) REFERENCES investments(investment_id)
        );

        CREATE TABLE annual_impairments (
            impairment_id     INTEGER PRIMARY KEY,
            investment_id     INTEGER NOT NULL,
            fiscal_year       INTEGER NOT NULL,
            charge_thousands  INTEGER NOT NULL,
            FOREIGN KEY (investment_id) REFERENCES investments(investment_id)
        );
        """
    )

    # ------------------------ populate ------------------------------------
    investments, positions, impairments = _base_dataset()

    cur.executemany(
        "INSERT INTO investments VALUES (?, ?, ?, ?);",
        investments,
    )

    cur.executemany(
        "INSERT INTO investment_positions VALUES (?, ?, ?);",
        positions,
    )

    cur.executemany(
        "INSERT INTO annual_impairments VALUES (?, ?, ?, ?);",
        impairments,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB that encodes the equity-investment data in a more complex form.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)"
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
