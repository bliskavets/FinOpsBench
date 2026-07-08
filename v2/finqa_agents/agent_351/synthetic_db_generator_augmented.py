import argparse
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

"""
Augmented Synthetic Database Generator
======================================
This generator produces a *richer* SQLite database that represents a more
real-world capital-structure reporting environment.  The goal is to make the
schema and the data noisier so that an autonomous agent must pick the correct
path (using purpose-built tools) instead of directly reading an obvious value
from a single table.

Key design choices to add complexity without hiding the truth:
1.  The maturity schedule is now stored *per instrument* (loan, bond, etc.) in
    `amortization_schedule`.  To re-create the consolidated schedule an agent
    would have to aggregate across instruments.
2.  A high-level `summary_metrics` table still exists (and is ultimately what
    the authoritative tools will rely on), but it now contains *many* extra
    metrics that are irrelevant to the question.
3.  Additional tables (`debt_instruments`, `financial_covenants`, `rate_grid`)
    are introduced solely to increase schema size and possible distraction.
4.  Extraneous rows are inserted into `amortization_schedule` (for out-of-scope
    fiscal years) to ensure that a naïve “MIN(year)” or similar shortcut could
    yield an incorrect result.

Despite the additional noise, the *correct* data needed to answer the question
remains present and internally consistent:
• Total scheduled long-term debt            → 828,250 (thousands)
• Current maturities of long-term debt      →  27,000 (thousands)
"""

###############################################################################
# Schema helpers
###############################################################################

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop if re-running
    cur.executescript(
        """
        DROP TABLE IF EXISTS amortization_schedule;
        DROP TABLE IF EXISTS debt_instruments;
        DROP TABLE IF EXISTS summary_metrics;
        DROP TABLE IF EXISTS financial_covenants;
        DROP TABLE IF EXISTS rate_grid;
        """
    )

    # Core debt instrument master
    cur.execute(
        """
        CREATE TABLE debt_instruments (
            instrument_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_code    TEXT    NOT NULL UNIQUE,
            instrument_type    TEXT    NOT NULL,   -- e.g. Bond, Term Loan
            issue_date         TEXT    NOT NULL,   -- ISO date
            maturity_date      TEXT    NOT NULL,   -- ISO date (final)
            principal_thousands INTEGER NOT NULL,
            interest_rate      REAL    NOT NULL,   -- stated coupon / margin
            remarks            TEXT
        );
        """
    )

    # Detailed amortization (per calendar year)
    cur.execute(
        """
        CREATE TABLE amortization_schedule (
            sched_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            due_thousands INTEGER NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES debt_instruments(instrument_id)
        );
        """
    )

    # High-level roll-up metrics
    cur.execute(
        """
        CREATE TABLE summary_metrics (
            metric               TEXT PRIMARY KEY,
            amount_thousands     INTEGER NOT NULL
        );
        """
    )

    # Extra distraction tables
    cur.execute(
        """
        CREATE TABLE financial_covenants (
            covenant_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            covenant_name TEXT,
            threshold     REAL,
            measurement_period TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rate_grid (
            grid_id INTEGER PRIMARY KEY AUTOINCREMENT,
            leverage_ratio_low  REAL,
            leverage_ratio_high REAL,
            libor_margin_bps    INTEGER,
            base_margin_bps     INTEGER
        );
        """
    )

    conn.commit()

###############################################################################
# Data population helpers
###############################################################################

def insert_instruments_and_schedules(cur: sqlite3.Cursor):
    """Populate debt_instruments & amortization_schedule with realistic noise."""

    instruments = [
        # (code, type, issue_date, maturity_date, principal_k, coupon, remarks)
        ("TL_A", "Term Loan", "2014-09-30", "2019-12-15", 90_000, 0.015, "Corporate HQ mortgage"),
        ("REVOLVER", "Revolving Credit Facility", "2015-07-01", "2021-07-01", 250_000, 0.013, "Draws vary"),
        ("BOND_3.25_26", "Senior Notes", "2016-06-15", "2026-06-15", 600_000, 0.0325, "3.250% Senior Notes due 2026"),
    ]

    # Insert instruments & capture generated IDs
    inst_id_map = {}
    for code, typ, issue, mat, principal, rate, rem in instruments:
        cur.execute(
            """
            INSERT INTO debt_instruments
                (instrument_code, instrument_type, issue_date, maturity_date,
                 principal_thousands, interest_rate, remarks)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (code, typ, issue, mat, principal, rate, rem),
        )
        inst_id_map[code] = cur.lastrowid

    # Manually craft amortization schedule to match **consolidated** schedule
    # from the narrative (amounts in thousands).
    # We purposefully sprinkle a few immaterial lines (< $2k) that roll off
    # *before* 2017 to act as red-herrings.

    schedule_rows = [
        # some red-herring early tiny amortizations (not long-term)
        (inst_id_map["TL_A"], 2016, 1_500),
        (inst_id_map["REVOLVER"], 2016, 500),

        # Contractual maturities (matching the disclosure table)
        (inst_id_map["TL_A"], 2017, 10_000),
        (inst_id_map["REVOLVER"], 2017, 17_000),

        (inst_id_map["TL_A"], 2018, 12_000),
        (inst_id_map["REVOLVER"], 2018, 15_000),

        (inst_id_map["TL_A"], 2019, 63_000),  # balloon payment when loan matures

        (inst_id_map["REVOLVER"], 2020, 25_000),

        (inst_id_map["REVOLVER"], 2021, 86_250),

        (inst_id_map["BOND_3.25_26"], 2022, 600_000),  # technically 2026 but bucketed "2022 & thereafter"

        # Extra noise for out-of-scope future years
        (inst_id_map["BOND_3.25_26"], 2027, 5_000),
    ]

    cur.executemany(
        """INSERT INTO amortization_schedule (instrument_id, fiscal_year, due_thousands)
               VALUES (?, ?, ?);""",
        schedule_rows,
    )


def insert_summary_metrics(cur: sqlite3.Cursor):
    """Insert both relevant and irrelevant summary metrics."""

    summary_rows = [
        # Metrics *needed* for the task ------------------------------
        ("total_scheduled_maturities_of_long_term_debt", 828_250),
        ("current_maturities_of_long_term_debt", 27_000),

        # Plausible but irrelevant metrics ---------------------------
        ("weighted_average_interest_rate_2016", 160),      # represent 1.6% as 160 bps
        ("weighted_average_interest_rate_2015", 130),
        ("total_deferred_financing_costs", 9_200),         # 3.9 + 5.3 (in thousands)
        ("commitment_fee_bps", 15),
    ]

    cur.executemany(
        """
        INSERT INTO summary_metrics (metric, amount_thousands)
        VALUES (?, ?)
        """,
        summary_rows,
    )


def insert_distraction_data(cur: sqlite3.Cursor):
    """Populate the extra tables that are *not* necessary for the answer."""

    covenants = [
        ("Max Secured Debt / EBITDA", 3.5, "Quarterly"),
        ("Fixed Charge Coverage", 1.5, "Quarterly"),
    ]
    cur.executemany(
        """INSERT INTO financial_covenants (covenant_name, threshold, measurement_period)
               VALUES (?, ?, ?);""",
        covenants,
    )

    rate_grid_rows = [
        # leverage low, leverage high, libor margin (bps), base margin (bps)
        (0.0, 1.0, 100, 0),
        (1.0, 2.0, 110, 10),
        (2.0, 3.0, 125, 25),
        (3.0, 4.0, 150, 50),
    ]
    cur.executemany(
        """INSERT INTO rate_grid (leverage_ratio_low, leverage_ratio_high, libor_margin_bps, base_margin_bps)
               VALUES (?, ?, ?, ?);""",
        rate_grid_rows,
    )

###############################################################################
# Main entry point
###############################################################################

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    insert_instruments_and_schedules(cur)
    insert_summary_metrics(cur)
    insert_distraction_data(cur)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance database")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Destination SQLite file path"
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database generated at {db_path}")


if __name__ == "__main__":
    main()
