import argparse
import sqlite3
import random
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py

This *augmented* generator builds a noticeably more complex schema than the
basic generator.  The data have been split into several related tables so that
an agent needs to follow foreign-key relations (or use higher-level tools) to
reach the information required to answer the target question:

    "The acquisition of Technoguide accounted for what percentage of shares
     outstanding?"

Key design choices for added complexity:

1.   The original two logical entities are now decomposed:
       •  share-affecting corporate actions are stored in two tables –
          `corporate_actions` (meta-data) and `share_changes` (numerics).
       •  Year-end outstanding share counts live inside a quarterly reporting
          table – `financial_reports`.  An agent has to pick quarter 4 to get
          the year-end number.

2.   Several *distractor* acquisitions and random share events are inserted so
     that keyword search alone is insufficient without an extra constraint
     (e.g. the correct year).

The generator remains fully deterministic given the fixed random seed so that
unit tests can rely on stable results.
"""

# ---------------------------------------------------------------------------
# Helper utilities                                                            |
# ---------------------------------------------------------------------------

RANDOM_SEED = 42
random.seed(RANDOM_SEED)

ACTION_TYPES = [
    ("acquisition", "M&A"),
    ("employee_stock_purchase_plan", "Incentive"),
    ("director_grant", "Incentive"),
    ("option_exercise", "Incentive"),
    ("secondary_offering", "Capital Raise"),
    ("share_buyback", "Capital Return"),
]


def random_date_in_year(year: int) -> str:
    """Return a random ISO-formatted date inside the given **year**."""
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    delta_days = (end - start).days
    return (start + timedelta(days=random.randint(0, delta_days))).isoformat()


# ---------------------------------------------------------------------------
# Main generation logic                                                       |
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be saved",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # Drop existing objects so that regeneration is idempotent           |
    # -------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS share_changes;
        DROP TABLE IF EXISTS corporate_actions;
        DROP TABLE IF EXISTS action_types;
        DROP TABLE IF EXISTS financial_reports;
        """
    )

    # -------------------------------------------------------------------
    # Schema Definition                                                  |
    # -------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE action_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE corporate_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_date TEXT NOT NULL,
            action_type_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            FOREIGN KEY(action_type_id) REFERENCES action_types(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE share_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            corporate_action_id INTEGER NOT NULL,
            shares_outstanding_delta INTEGER NOT NULL,
            FOREIGN KEY(corporate_action_id) REFERENCES corporate_actions(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,        -- e.g. '2002-12-31'
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,         -- 1-4
            outstanding_shares INTEGER NOT NULL
        )
        """
    )

    # Indexes for performance (also useful for an agent relying on SQL-lite's
    # query planner if a dev agent accidentally uses SQL).
    cur.executescript(
        """
        CREATE INDEX idx_ca_type       ON corporate_actions(action_type_id);
        CREATE INDEX idx_ca_date       ON corporate_actions(action_date);
        CREATE INDEX idx_sc_corp       ON share_changes(corporate_action_id);
        CREATE INDEX idx_fr_year_qtr   ON financial_reports(year, quarter);
        """
    )

    # -------------------------------------------------------------------
    # Populate reference tables                                           |
    # -------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO action_types (name, category) VALUES (?, ?)",
        ACTION_TYPES,
    )

    # Helper map from type name to id for convenience
    cur.execute("SELECT id, name FROM action_types")
    action_type_id = {name: _id for _id, name in cur.fetchall()}

    # 1. Insert the **critical** Technoguide acquisition (2002-10-15)
    cur.execute(
        """
        INSERT INTO corporate_actions (action_date, action_type_id, description)
        VALUES (?, ?, ?)
        """,
        ("2002-10-15", action_type_id["acquisition"], "Acquisition of Technoguide completed"),
    )
    technoguide_action_id = cur.lastrowid

    cur.execute(
        """
        INSERT INTO share_changes (corporate_action_id, shares_outstanding_delta)
        VALUES (?, ?)
        """,
        (technoguide_action_id, 1_347_485),
    )

    # 2. Insert a handful of **distractor** acquisitions & events
    DISTRACTOR_ACQ = [
        ("2001-03-22", "Acquisition of GeoVetica"),
        ("2003-07-11", "Acquisition of Petronexus"),
        ("2002-05-08", "Partial stake in Basalt Energy"),
    ]
    for dt, desc in DISTRACTOR_ACQ:
        cur.execute(
            "INSERT INTO corporate_actions (action_date, action_type_id, description) VALUES (?,?,?)",
            (dt, action_type_id["acquisition"], desc),
        )
        ca_id = cur.lastrowid
        # Random but plausible share deltas (between 1M and 8M)
        delta = random.randint(1_000_000, 8_000_000)
        cur.execute(
            "INSERT INTO share_changes (corporate_action_id, shares_outstanding_delta) VALUES (?, ?)",
            (ca_id, delta),
        )

    # 3. Generate **random filler** incentive events (options, grants, etc.)
    def generate_filler_events(year: int, n: int = 8):
        for _ in range(n):
            atype = random.choice([
                "employee_stock_purchase_plan",
                "director_grant",
                "option_exercise",
                "secondary_offering",
                "share_buyback",
            ])
            desc = atype.replace("_", " ").title()
            cur.execute(
                "INSERT INTO corporate_actions (action_date, action_type_id, description) VALUES (?,?,?)",
                (random_date_in_year(year), action_type_id[atype], desc),
            )
            ca_id = cur.lastrowid
            # Positive for issuance, negative for buybacks
            sign = -1 if atype == "share_buyback" else 1
            delta = sign * random.randint(1000, 2_500_000)
            cur.execute(
                "INSERT INTO share_changes (corporate_action_id, shares_outstanding_delta) VALUES (?, ?)",
                (ca_id, delta),
            )

    for yr in (2001, 2002, 2003):
        generate_filler_events(yr, n=10)

    # 4. Populate quarterly financial reports (including Q4 year-end numbers).
    #    We ensure that **2002 Q4** contains the exact denominator required.

    def insert_financial_report(year: int, quarter: int, outstanding: int):
        report_date = {
            1: f"{year}-03-31",
            2: f"{year}-06-30",
            3: f"{year}-09-30",
            4: f"{year}-12-31",
        }[quarter]
        cur.execute(
            "INSERT INTO financial_reports (report_date, year, quarter, outstanding_shares) VALUES (?,?,?,?)",
            (report_date, year, quarter, outstanding),
        )

    # Helper to fabricate slightly fluctuating share counts around a base
    def random_outstanding(base: int) -> int:
        fluct = random.randint(-5_000_000, 5_000_000)
        return max(base + fluct, 400_000_000)  # keep positive & reasonable

    YEAR_BASE = {2001: 570_000_000, 2002: 580_000_000, 2003: 586_000_000}

    for yr in (2001, 2002, 2003):
        for q in (1, 2, 3):
            insert_financial_report(yr, q, random_outstanding(YEAR_BASE[yr]))
        # Quarter 4 – use *exact* value for 2002, random for others
        if yr == 2002:
            insert_financial_report(yr, 4, 582_173_115)  # critical denominator
        else:
            insert_financial_report(yr, 4, random_outstanding(YEAR_BASE[yr]))

    # Commit and close
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
