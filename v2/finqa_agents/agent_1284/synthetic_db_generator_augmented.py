import argparse
import os
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script generates a more elaborate SQLite database than the minimal version
from step-2.  
The aim is to:
  • keep all the information that is strictly necessary to solve the target
    question, **but**
  • embed it into a richer financial-reporting environment with extra tables
    and many potentially distracting rows.

The core information needed is:
  – Beginning non-vested balance for FY-2011  →  556,186
  – Shares vested / transferred during FY-2011 → −136,058
  – (Actual) grants during FY-2011            →  354,660  (used only to be
                                                excluded later)
  – Ending non-vested balance FY-2011         →  774,788 (not strictly needed
                                                for the computation, but kept
                                                for completeness)

The schema below intentionally splits the data into several tables so that an
agent will need to reason across them via higher-level tools (added in the next
step).
"""

###############################################################################
# Helper functions
###############################################################################

def _create_tables(conn: sqlite3.Connection) -> None:
    """Create all tables required for the augmented synthetic database."""

    # 1) Balance snapshots of performance share units
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS share_unit_balances (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year   INTEGER      NOT NULL,
            snapshot      TEXT         NOT NULL,  -- BEGINNING or ENDING
            units         INTEGER      NOT NULL,
            vesting_status TEXT        NOT NULL   -- e.g. 'non-vested', 'vested'
        );
        """
    )

    # 2) In-year events (grants, vesting, cancellations, etc.)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS share_unit_events (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER     NOT NULL,
            event_type   TEXT        NOT NULL,   -- GRANT / VESTING / CANCELLATION
            units        INTEGER     NOT NULL,   -- signed value; negative for outflow
            award_plan   TEXT,                   -- e.g. 'Legacy Frontier', 'Main Plan'
            notes        TEXT
        );
        """
    )

    # 3) Completely unrelated tables – potential distractions for the agent
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS employee_awards (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id  INTEGER,
            award_type   TEXT,
            units        INTEGER,
            grant_date   TEXT
        );
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS marketable_securities (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            security_name TEXT,
            shares        INTEGER,
            fair_value    REAL,
            as_of_date    TEXT
        );
        """
    )

    conn.commit()


def _populate_core_financial_data(conn: sqlite3.Connection) -> None:
    """Insert rows that encode the real information our task depends on."""

    # ---------------------------------------------------------------------
    # 1) Balance snapshots (BEGINNING / ENDING) for several fiscal years
    # ---------------------------------------------------------------------
    balances = [
        # FY-2010 (noise)
        (2010, "BEGINNING", 400_000, "non-vested"),
        (2010, "ENDING",    420_000, "non-vested"),
        # FY-2011 (critical year!)
        (2011, "BEGINNING", 556_186, "non-vested"),
        (2011, "ENDING",    774_788, "non-vested"),
        # FY-2012 (noise)
        (2012, "BEGINNING", 774_788, "non-vested"),
        (2012, "ENDING",    800_000, "non-vested"),
    ]
    conn.executemany(
        """
        INSERT INTO share_unit_balances (fiscal_year, snapshot, units, vesting_status)
        VALUES (?, ?, ?, ?);
        """,
        balances,
    )

    # ---------------------------------------------------------------------
    # 2) In-year events for multiple fiscal years (grants, vesting, etc.)
    # ---------------------------------------------------------------------
    events = [
        # FY-2010 (noise)
        (2010, "GRANT",   50_000, "Main Plan", "Annual grant"),
        (2010, "VESTING", -30_000, "Main Plan", "Regular vesting"),
        # FY-2011 (CRITICAL DATA)
        (2011, "GRANT",   354_660, "Mixed", "Includes 225,116 legacy units"),
        (2011, "VESTING", -136_058, "Main Plan", "Transfer to recipients"),
        # Additional distraction events FY-2011
        (2011, "CANCELLATION", -5_000, "Main Plan", "Forfeitures"),
        # FY-2012 (noise)
        (2012, "GRANT",   60_000, "Main Plan", "Annual grant"),
        (2012, "VESTING", -34_788, "Main Plan", "Regular vesting"),
    ]
    conn.executemany(
        """
        INSERT INTO share_unit_events (fiscal_year, event_type, units, award_plan, notes)
        VALUES (?, ?, ?, ?, ?);
        """,
        events,
    )

    conn.commit()


def _populate_noise_tables(conn: sqlite3.Connection) -> None:
    """Insert distracting / irrelevant rows into auxiliary tables."""

    # employee_awards – completely irrelevant to the target computation
    dummy_awards = [
        (101, "Cash Bonus", 10_000, "2011-01-15"),
        (102, "RSU",        2_000,  "2011-02-20"),
        (103, "Stock Option", 5_000, "2011-03-10"),
    ]
    conn.executemany(
        """
        INSERT INTO employee_awards (employee_id, award_type, units, grant_date)
        VALUES (?, ?, ?, ?);
        """,
        dummy_awards,
    )

    # marketable_securities – also irrelevant noise
    today = datetime.today().strftime("%Y-%m-%d")
    securities = [
        ("US Treasury 2Y", 1_000, 99_500.00, today),
        ("Municipal Bond A", 500,  50_250.50, today),
        ("Connacher Oil & Gas", 1_000_000,  2_600_000.00, today),
    ]
    conn.executemany(
        """
        INSERT INTO marketable_securities (security_name, shares, fair_value, as_of_date)
        VALUES (?, ?, ?, ?);
        """,
        securities,
    )

    conn.commit()

###############################################################################
# Main entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/replaced.",
    )
    args = parser.parse_args()

    db_path = args.output
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # (Re)create DB from scratch on every run
    if os.path.exists(db_path):
        os.remove(db_path)

    with sqlite3.connect(db_path) as conn:
        _create_tables(conn)
        _populate_core_financial_data(conn)
        _populate_noise_tables(conn)

    print(f"Synthetic augmented database created at: {db_path}")


if __name__ == "__main__":
    main()
