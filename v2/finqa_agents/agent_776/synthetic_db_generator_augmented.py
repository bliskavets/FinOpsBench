import argparse
import sqlite3
import os
from datetime import datetime

"""
This generator builds a *richer* synthetic finance-oriented SQLite database.  
The bonus-depreciation information required to answer the target question is
now buried behind two indirection layers (legislative acts ➜ provisions ➜
bonus rates) and surrounded by various unrelated tables/rows meant to serve as
potential distractions for autonomous agents.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec(cur, sql: str, params: tuple | None = None):
    """Convenience wrapper that executes SQL and silences foreign-key errors
    when dropping tables that might not exist."""
    try:
        cur.execute(sql) if params is None else cur.execute(sql, params)
    except sqlite3.OperationalError:
        # Most likely the table didn't exist while dropping – ignore.
        pass


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    """Create all tables needed for the augmented environment."""

    # Ensure foreign keys are enforced
    cur.execute("PRAGMA foreign_keys = ON;")

    # 1) Legislative acts table (1 row per act)
    _exec(cur, "DROP TABLE IF EXISTS acts;")
    cur.execute(
        """
        CREATE TABLE acts (
            act_id INTEGER PRIMARY KEY,
            act_name TEXT NOT NULL,
            enactment_date TEXT NOT NULL -- ISO date string
        );
        """
    )

    # 2) Provisions table (each provision belongs to an act)
    _exec(cur, "DROP TABLE IF EXISTS provisions;")
    cur.execute(
        """
        CREATE TABLE provisions (
            provision_id INTEGER PRIMARY KEY,
            act_id INTEGER NOT NULL,
            provision_title TEXT NOT NULL,
            FOREIGN KEY (act_id) REFERENCES acts(act_id)
        );
        """
    )

    # 3) Bonus-depreciation rates (each rate is tied to a provision)
    _exec(cur, "DROP TABLE IF EXISTS bonus_depreciation_rates;")
    cur.execute(
        """
        CREATE TABLE bonus_depreciation_rates (
            year INTEGER NOT NULL,
            qualified_investment_type TEXT NOT NULL,
            bonus_rate_percent INTEGER NOT NULL,
            provision_id INTEGER NOT NULL,
            PRIMARY KEY (year, qualified_investment_type),
            FOREIGN KEY (provision_id) REFERENCES provisions(provision_id)
        );
        """
    )

    # 4) Additional distraction: macro economic indicators
    _exec(cur, "DROP TABLE IF EXISTS economic_indicators;")
    cur.execute(
        """
        CREATE TABLE economic_indicators (
            indicator_id INTEGER PRIMARY KEY,
            indicator_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        );
        """
    )

    # 5) Another distraction: company financing events
    _exec(cur, "DROP TABLE IF EXISTS financing_events;")
    cur.execute(
        """
        CREATE TABLE financing_events (
            event_id INTEGER PRIMARY KEY,
            event_date TEXT NOT NULL,
            event_type TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )


# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def populate_data(cur: sqlite3.Cursor):
    """Insert synthetic, yet realistic, data into the tables."""

    # Insert acts (one relevant, one irrelevant)
    acts = [
        (1, "Tax Relief, Unemployment Insurance Reauthorization, and Job Creation Act of 2010", "2010-12-17"),
        (2, "Economic Stimulus Act of 2008", "2008-02-13"),  # irrelevant for the question
    ]
    cur.executemany("INSERT INTO acts (act_id, act_name, enactment_date) VALUES (?, ?, ?);", acts)

    # Insert provisions – link to acts
    provisions = [
        (1, 1, "Bonus depreciation for qualified investments"),
        (2, 2, "Section 179 expensing increase"),  # unrelated
    ]
    cur.executemany(
        "INSERT INTO provisions (provision_id, act_id, provision_title) VALUES (?, ?, ?);",
        provisions,
    )

    # Insert bonus depreciation rates (relevant & distractor years)
    bonus_rates = [
        # Relevant data derived from the scenario
        (2011, "capital additions", 100, 1),
        (2012, "capital additions", 50, 1),

        # Additional noisy data to increase search space
        (2008, "capital additions", 50, 2),  # from 2008 stimulus, irrelevant
        (2009, "capital additions", 0, 2),   # placeholder/no bonus
        (2010, "capital additions", 50, 1),  # transitional year ‑ could confuse agent
    ]
    cur.executemany(
        """
        INSERT INTO bonus_depreciation_rates
            (year, qualified_investment_type, bonus_rate_percent, provision_id)
        VALUES (?, ?, ?, ?);
        """,
        bonus_rates,
    )

    # Populate distraction tables -----------------------------------------

    # Economic indicators (pure noise for the task)
    indicators = [
        (1, "GDP_Growth", 2011, 2.5),
        (2, "GDP_Growth", 2012, 2.3),
        (3, "Unemployment_Rate", 2011, 8.9),
        (4, "Unemployment_Rate", 2012, 8.1),
    ]
    cur.executemany(
        "INSERT INTO economic_indicators (indicator_id, indicator_name, year, value) VALUES (?, ?, ?, ?);",
        indicators,
    )

    # Financing events (also noise)
    events = [
        (1, "2011-03-15", "Bond_Issuance", 750),
        (2, "2012-06-10", "Commercial_Paper_Roll", 300),
        (3, "2012-12-05", "Equity_Buyback", -500),
    ]
    cur.executemany(
        "INSERT INTO financing_events (event_id, event_date, event_type, amount_millions) VALUES (?, ?, ?, ?);",
        events,
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def create_database(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
