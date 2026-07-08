import argparse
import random
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This is the *augmented* version of the database generator.                  
#                                                                             
# Compared with the base version (synthetic_db_generator.py) this script:      
#   1. introduces a more granular, relational schema (two tables instead of   
#      one);                                                                  
#   2. adds several other retirement-related plans with plausible but         
#      irrelevant numbers (noise);                                            
#   3. stores multiple metrics (obligation, assets, contribution, etc.)       
#      inside one generic metrics table, thereby forcing any user to perform  
#      at least one *join* or two tool calls to reach the answer;             
#   4. widens the temporal scope to 2010-2020, again to make the search space 
#      bigger.                                                                
#                                                                             
# The *true* answer still lives in the data rows for the plan that has the    
# code "MRRP" for the year 2012:                                              
#            metric       amount (mUSD)
#              assets          18.4
#              obligation      22.7
# -----------------------------------------------------------------------------


# --------------------------- schema helpers ----------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Master data for plans
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS retirement_plans (
            plan_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_code  TEXT UNIQUE NOT NULL,   -- short identifier, e.g. 'MRRP'
            plan_name  TEXT NOT NULL          -- human-readable name
        );
        """
    )

    # Generic table for yearly metrics.  One row per (plan, year, metric).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            plan_id    INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            metric     TEXT    NOT NULL,      -- e.g. 'assets', 'obligation'
            amount     REAL    NOT NULL,      -- stored in *millions* USD
            PRIMARY KEY (plan_id, year, metric),
            FOREIGN KEY (plan_id) REFERENCES retirement_plans(plan_id)
        );
        """
    )
    conn.commit()


# --------------------------- data population ---------------------------------

MRRP_ASSETS = {2011: 17.7, 2012: 18.4, 2013: 19.1}
MRRP_OBLIG = {2011: 21.6, 2012: 22.7, 2013: 23.3}


def insert_plan(cur, code: str, name: str) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO retirement_plans (plan_code, plan_name) VALUES (?, ?);",
        (code, name),
    )
    cur.execute("SELECT plan_id FROM retirement_plans WHERE plan_code = ?;", (code,))
    return cur.fetchone()[0]


def populate_mrrp(cur):
    """Insert the *true* data rows for the MRRP plan (plan code 'MRRP')."""
    plan_id = insert_plan(cur, "MRRP", "Comex Members 2019 Recognition and Retention Plan")

    rows = []
    for yr in MRRP_ASSETS.keys():
        rows.append((plan_id, yr, "assets", MRRP_ASSETS[yr]))
        rows.append((plan_id, yr, "obligation", MRRP_OBLIG[yr]))

    cur.executemany(
        "INSERT OR REPLACE INTO financial_metrics (plan_id, year, metric, amount) VALUES (?, ?, ?, ?);",
        rows,
    )


# -------- helpers for generating *noise* data that is irrelevant ------------

RNG = random.Random(42)


def random_amount(base: float) -> float:
    """Generate a random amount around *base* with ±20 % variation."""
    return round(base * (0.8 + 0.4 * RNG.random()), 1)


def populate_noise_plans(cur):
    """Insert several other plans with plausible but irrelevant metrics."""
    dummy_plans = [
        ("SSP", "Supplemental Savings Plan"),
        ("DCP", "Deferred Compensation Plan"),
        ("K401", "Qualified 401(k) Plan"),
        ("DBP", "Defined Benefit Pension Plan"),
        ("ESP", "Executive Stock Plan"),
    ]

    for code, name in dummy_plans:
        pid = insert_plan(cur, code, name)
        for year in range(2010, 2021):
            # fabricate some numbers that look reasonable but carry no meaning
            assets = random_amount(120.0)
            obligation = random_amount(assets * 0.9)
            contribution = random_amount(5.0)
            cur.executemany(
                "INSERT OR REPLACE INTO financial_metrics (plan_id, year, metric, amount) VALUES (?, ?, ?, ?);",
                [
                    (pid, year, "assets", assets),
                    (pid, year, "obligation", obligation),
                    (pid, year, "contribution", contribution),
                ],
            )


# --------------------------- main entry-point --------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    # Ensure target directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        cur = conn.cursor()
        populate_mrrp(cur)
        populate_noise_plans(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()