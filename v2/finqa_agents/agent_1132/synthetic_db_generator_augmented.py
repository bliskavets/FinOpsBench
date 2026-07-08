#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

Creates a *richer* SQLite database that encodes the same basic facts as the
minimal version (see ``synthetic_db_generator.py``) but in a more fragmented,
real-world looking schema.  The goal is to lengthen the reasoning path an agent
has to follow.

Schema (augmented version)
--------------------------
1. portfolio_snapshots
       snapshot_id  INTEGER PRIMARY KEY AUTOINCREMENT
       year         INTEGER NOT NULL
       measurement  TEXT    NOT NULL    -- "period_end" / "average" / etc.
       UNIQUE(year, measurement)

2. portfolio_components
       component_id INTEGER PRIMARY KEY AUTOINCREMENT
       snapshot_id  INTEGER NOT NULL             -- FK → portfolio_snapshots
       asset_class  TEXT    NOT NULL             -- e.g. "HTM", "AFS", "Trading"
       amount_millions REAL NOT NULL             -- value in millions USD

3. unit_conversions  (utility table, mostly to add indirection)
       from_unit TEXT PRIMARY KEY    -- "millions"
       to_unit   TEXT NOT NULL       -- "billions"
       factor    REAL NOT NULL       -- multiply by this factor to convert

4. currency_rates (completely *irrelevant* noise table)
       date TEXT
       currency TEXT
       usd_rate REAL

Only (1)–(3) are relevant to the task; (4) is present to distract.
"""
import argparse
import sqlite3
from pathlib import Path
import random
from datetime import date, timedelta

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
#  Data ­– crafted so that the correct answer is still 323.6 (US$ bn)
# ---------------------------------------------------------------------------

SNAPSHOT_META = [
    # year, measurement
    (2011, "period_end"),
    (2011, "average"),
    (2012, "period_end"),
    (2012, "average"),
    (2013, "period_end"),
    (2013, "average"),
]

# Component breakdowns per snapshot (amounts in **millions**)
# Only "period_end" snapshots need an accurate split; the others can be noise.
COMPONENTS_TEMPLATE = {
    (2011, "period_end"): {
        "HTM": 0.0,
        "AFS": 300_000.0,
        "Trading": 55_605.0,  # total 355,605
    },
    (2012, "period_end"): {
        "HTM": 0.0,
        "AFS": 320_000.0,
        "Trading": 45_421.0,  # total 365,421
    },
    (2013, "period_end"): {
        "HTM": 24_000.0,      # 24.0 bn -> 24,000 mn
        "AFS": 300_000.0,
        "Trading": 23_562.0,  # 300k + 23,562 + 24,000 = 347,562
    },
}

# For *average* snapshots we insert arbitrary but plausible figures (noise).
RNG = random.Random(42)

def _random_component_split(total_mn: float):
    """Return a random split of *total_mn* into three arbitrary asset classes."""
    a = RNG.uniform(0.3, 0.6)
    b = RNG.uniform(0.1, 0.3)
    c = 1.0 - a - b
    return {
        "AFS": round(total_mn * a, 2),
        "Trading": round(total_mn * b, 2),
        "Other": round(total_mn * c, 2),
    }

AVERAGE_TOTALS = {  # (*year*) → millions USD
    2011: 330_885.0,
    2012: 358_029.0,
    2013: 353_712.0,
}

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS portfolio_snapshots (
            snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            measurement TEXT    NOT NULL,
            UNIQUE(year, measurement)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS portfolio_components (
            component_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id     INTEGER NOT NULL,
            asset_class     TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES portfolio_snapshots(snapshot_id)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unit_conversions (
            from_unit TEXT PRIMARY KEY,
            to_unit   TEXT NOT NULL,
            factor    REAL NOT NULL
        );
        """
    )
    # Irrelevant distraction table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency_rates (
            date TEXT,
            currency TEXT,
            usd_rate REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # -----------------------------
    # unit_conversions (only one row is needed)
    # -----------------------------
    cur.execute(
        "INSERT OR REPLACE INTO unit_conversions (from_unit, to_unit, factor) VALUES ('millions', 'billions', 0.001);"
    )

    # -----------------------------
    # portfolio_snapshots & components
    # -----------------------------
    snapshot_id_map = {}
    for year, measurement in SNAPSHOT_META:
        cur.execute(
            "INSERT INTO portfolio_snapshots (year, measurement) VALUES (?, ?);",
            (year, measurement),
        )
        snapshot_id = cur.lastrowid
        snapshot_id_map[(year, measurement)] = snapshot_id

    # Period-end precise splits
    for (year, measurement), split in COMPONENTS_TEMPLATE.items():
        sid = snapshot_id_map[(year, measurement)]
        for asset_class, amount in split.items():
            cur.execute(
                "INSERT INTO portfolio_components (snapshot_id, asset_class, amount_millions) VALUES (?, ?, ?);",
                (sid, asset_class, amount),
            )

    # Average (noise) snapshots – generate on the fly
    for year in [2011, 2012, 2013]:
        total = AVERAGE_TOTALS[year]
        split = _random_component_split(total)
        sid = snapshot_id_map[(year, "average")]
        for asset_class, amount in split.items():
            cur.execute(
                "INSERT INTO portfolio_components (snapshot_id, asset_class, amount_millions) VALUES (?, ?, ?);",
                (sid, asset_class, amount),
            )

    # -----------------------------
    # currency_rates – irrelevant filler data (one year of fake daily EURUSD)
    # -----------------------------
    start = date(2013, 1, 1)
    for i in range(365):
        d = start + timedelta(days=i)
        rate = round(RNG.uniform(1.25, 1.40), 4)
        cur.execute(
            "INSERT INTO currency_rates (date, currency, usd_rate) VALUES (?, 'EUR', ?);",
            (d.isoformat(), rate),
        )

    conn.commit()

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database written to {db_path.resolve()}")


if __name__ == "__main__":
    main()
