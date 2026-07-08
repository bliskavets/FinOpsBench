import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database than the minimal version.  The schema is
split into several inter-linked tables and contains plenty of extra rows that
are **irrelevant** for the benchmark question so that an agent must reason
through the proper joins / tool calls to unearth the correct number.

Schema (all primary-key columns are AUTOINCREMENT):

    banks
        id          INTEGER  PK
        name        TEXT     UNIQUE

    report_periods
        id          INTEGER  PK
        year        INTEGER           e.g. 2013
        period      TEXT              'MAR', 'JUN', 'SEP', 'DEC'

    risk_weighted_assets
        bank_id         INTEGER  FK → banks(id)
        period_id       INTEGER  FK → report_periods(id)
        value_millions  INTEGER          -- *already* in millions USD
        PRIMARY KEY (bank_id, period_id)

    tier1_capital      -- present for realism / noise (not needed to solve task)
        bank_id         INTEGER  FK
        period_id       INTEGER  FK
        value_millions  INTEGER
        PRIMARY KEY (bank_id, period_id)

Only one specific row – GS Bank USA, December 2013, RWA = 134 935 – is
required to answer the benchmark.  The generator therefore ensures that this
row is present **exactly** with that value.  Everything else is filler / decoy.
"""

def build_db(db_path: Path):
    # Overwrite any existing file
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE banks (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE report_periods (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER NOT NULL,
            period TEXT    NOT NULL  -- 'MAR', 'JUN', 'SEP', 'DEC'
        );

        CREATE TABLE risk_weighted_assets (
            bank_id        INTEGER NOT NULL,
            period_id      INTEGER NOT NULL,
            value_millions INTEGER NOT NULL,
            PRIMARY KEY (bank_id, period_id),
            FOREIGN KEY (bank_id)   REFERENCES banks(id),
            FOREIGN KEY (period_id) REFERENCES report_periods(id)
        );

        CREATE TABLE tier1_capital (
            bank_id        INTEGER NOT NULL,
            period_id      INTEGER NOT NULL,
            value_millions INTEGER NOT NULL,
            PRIMARY KEY (bank_id, period_id),
            FOREIGN KEY (bank_id)   REFERENCES banks(id),
            FOREIGN KEY (period_id) REFERENCES report_periods(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate reference data – banks & periods
    # ------------------------------------------------------------------
    banks = [
        "GS Bank USA",            # id will become 1
        "Example National Bank",  # decoy 1
        "Fictional Savings & Loan" # decoy 2
    ]
    cur.executemany("INSERT INTO banks (name) VALUES (?);", [(b,) for b in banks])

    periods = []  # (year, period)
    for yr in range(2011, 2015):
        for prd in ("MAR", "JUN", "SEP", "DEC"):
            periods.append((yr, prd))
    cur.executemany("INSERT INTO report_periods (year, period) VALUES (?, ?);", periods)

    # Helper to fetch FK ids quickly ------------------------------------------------
    def get_bank_id(name: str) -> int:
        cur.execute("SELECT id FROM banks WHERE name = ?;", (name,))
        return cur.fetchone()[0]

    def get_period_id(year: int, period: str) -> int:
        cur.execute("SELECT id FROM report_periods WHERE year = ? AND period = ?;", (year, period))
        return cur.fetchone()[0]

    # ------------------------------------------------------------------
    # Insert the *critical* RWA value for GS Bank USA (Dec-2013)
    # ------------------------------------------------------------------
    gs_id = get_bank_id("GS Bank USA")
    dec2013_id = get_period_id(2013, "DEC")
    cur.execute(
        "INSERT INTO risk_weighted_assets (bank_id, period_id, value_millions) VALUES (?, ?, ?);",
        (gs_id, dec2013_id, 134_935),
    )

    # Also insert Tier-1 capital for realism (not used in the answer)
    cur.execute(
        "INSERT INTO tier1_capital (bank_id, period_id, value_millions) VALUES (?, ?, ?);",
        (gs_id, dec2013_id, 20_086),
    )

    # ------------------------------------------------------------------
    # Generate **decoy** data for other banks / periods to increase noise
    # ------------------------------------------------------------------
    random.seed(42)
    all_bank_ids = [get_bank_id(name) for name in banks]
    all_period_ids = [row[0] for row in cur.execute("SELECT id FROM report_periods;").fetchall()]

    for b_id in all_bank_ids:
        for p_id in all_period_ids:
            # Skip the *real* row (already inserted) to avoid UNIQUE constraint issues
            if b_id == gs_id and p_id == dec2013_id:
                continue

            # Insert a risk-weighted asset value sometime between 50 000 and 200 000
            cur.execute(
                "INSERT INTO risk_weighted_assets (bank_id, period_id, value_millions) VALUES (?, ?, ?);",
                (b_id, p_id, random.randint(50_000, 200_000)),
            )

            # Insert a matching (but decoy) Tier-1 capital figure (roughly 10–20 % of RWA)
            cur.execute(
                "INSERT INTO tier1_capital (bank_id, period_id, value_millions) VALUES (?, ?, ?);",
                (b_id, p_id, random.randint(6_000, 40_000)),
            )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))
