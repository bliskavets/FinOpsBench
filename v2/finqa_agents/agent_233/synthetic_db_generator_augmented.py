import argparse
import random
import sqlite3
from datetime import datetime

"""
Augmented Synthetic Database Generator
--------------------------------------
This script expands upon the minimal database created in the *base* stage by
introducing additional – mostly irrelevant – financial data so that an agent
faces a more realistic (and potentially distracting) environment.

Schema Overview
===============
1. obligations_quarterly
   • year INTEGER
   • quarter TEXT   -- 'Q1', 'Q2', 'Q3', 'Q4'
   • obligation_million REAL
   PRIMARY-KEY (year, quarter)

2. obligations_adjustments (noise table – *NOT* required for the answer)
   • adj_id INTEGER PRIMARY KEY
   • year INTEGER
   • description TEXT
   • amount_million REAL
   • recorded_at TEXT   -- ISO timestamp

3. company_revenue (additional noise)
   • year INTEGER PRIMARY KEY
   • revenue_million REAL

Only *obligations_quarterly* is relevant to answer the question, but the other
objects make the playground richer so that the shortest reasoning path is less
obvious.
"""

# ---------------------------------------------------------------------------
# Deterministic quarterly series we care about
# ---------------------------------------------------------------------------
REAL_OBLIGATIONS = {
    2008: {"Q1": 930.0, "Q2": 940.0, "Q3": 950.0, "Q4": 965.0},
    2009: {"Q1": 1000.0, "Q2": 1050.0, "Q3": 1080.0, "Q4": 1102.0},
}

# Optionally pad the DB with more years to increase noise
EXTRA_YEARS = [2006, 2007, 2010, 2011]


def _generate_noisy_quarterly_values(base: float) -> dict:
    """Return a dict with pseudo-random quarterly numbers around *base* value."""
    noise = {}
    running = base
    for q in ("Q1", "Q2", "Q3", "Q4"):
        # add small random walk so numbers "+feel" realistic
        running += random.uniform(-5, 5)
        noise[q] = round(running, 1)
    return noise


def create_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1) obligations_quarterly
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations_quarterly (
            year INTEGER NOT NULL,
            quarter TEXT  NOT NULL,
            obligation_million REAL NOT NULL,
            PRIMARY KEY (year, quarter)
        );
        """
    )

    # 2) obligations_adjustments (noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations_adjustments (
            adj_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            description TEXT,
            amount_million REAL,
            recorded_at TEXT
        );
        """
    )

    # 3) company_revenue (noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_revenue (
            year INTEGER PRIMARY KEY,
            revenue_million REAL
        );
        """
    )

    # --------------------------------------------------------------------
    # Populate obligations_quarterly
    # --------------------------------------------------------------------
    quarterly_rows = []
    for year, quarters in REAL_OBLIGATIONS.items():
        for q, value in quarters.items():
            quarterly_rows.append((year, q, value))

    # Insert extra noisy years
    for yr in EXTRA_YEARS:
        # take some arbitrary base so it does not match real answer years
        base_val = random.uniform(800, 1200)
        noisy_q_vals = _generate_noisy_quarterly_values(base_val)
        for q, v in noisy_q_vals.items():
            quarterly_rows.append((yr, q, v))

    cur.executemany(
        "INSERT OR REPLACE INTO obligations_quarterly (year, quarter, obligation_million) VALUES (?, ?, ?);",
        quarterly_rows,
    )

    # Populate adjustments with irrelevant records
    for i in range(1, 31):
        yr = random.choice(EXTRA_YEARS + [2008, 2009])
        cur.execute(
            "INSERT INTO obligations_adjustments (year, description, amount_million, recorded_at) VALUES (?, ?, ?, ?);",
            (
                yr,
                f"Random adjustment #{i}",
                round(random.uniform(-20, 20), 2),
                datetime.utcnow().isoformat(timespec="seconds"),
            ),
        )

    # Populate company revenue with more noise
    for yr in EXTRA_YEARS + [2008, 2009]:
        cur.execute(
            "INSERT OR REPLACE INTO company_revenue (year, revenue_million) VALUES (?, ?);",
            (yr, round(random.uniform(10000, 20000), 1)),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB with extra noise")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()