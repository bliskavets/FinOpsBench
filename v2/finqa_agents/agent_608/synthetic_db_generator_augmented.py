import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a more elaborate SQLite database modelling equity-repurchase programmes.
The schema is deliberately split into multiple related tables so that answering
our Motorola question requires following foreign-key relations.

Schema
------
repurchase_programs
    id              INTEGER PK
    company         TEXT                -- "Motorola" etc.
    program_name    TEXT
    authorised_usd  REAL                -- programme size (e.g. 4 000 000 000)
    start_date      TEXT ISO-8601
    end_date        TEXT ISO-8601

repurchase_periods
    id              INTEGER PK
    program_id      INTEGER  FK → repurchase_programs(id)
    label           TEXT                -- e.g. "10/2/05 to 10/29/05"
    start_date      TEXT ISO-8601
    end_date        TEXT ISO-8601

period_avg_prices          -- keeps the average execution price
    period_id      INTEGER  PK  FK → repurchase_periods(id)
    avg_price_usd  REAL

period_remaining_authorisation  -- how much $ was still authorised at period end
    period_id          INTEGER  PK  FK → repurchase_periods(id)
    remaining_usd      REAL

Extra (noise) tables populate the DB with data that are *not* needed to answer
the target question, making the environment harder for an agent.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ----------------------------------------------------------------------------
# Helper utilities
# ----------------------------------------------------------------------------

def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# ----------------------------------------------------------------------------
# Schema creation
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_programs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company         TEXT NOT NULL,
            program_name    TEXT NOT NULL,
            authorised_usd  REAL NOT NULL,
            start_date      TEXT NOT NULL,
            end_date        TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id  INTEGER NOT NULL REFERENCES repurchase_programs(id) ON DELETE CASCADE,
            label       TEXT  NOT NULL,
            start_date  TEXT  NOT NULL,
            end_date    TEXT  NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS period_avg_prices (
            period_id       INTEGER PRIMARY KEY REFERENCES repurchase_periods(id) ON DELETE CASCADE,
            avg_price_usd   REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS period_remaining_authorisation (
            period_id       INTEGER PRIMARY KEY REFERENCES repurchase_periods(id) ON DELETE CASCADE,
            remaining_usd   REAL NOT NULL
        );
        """
    )

    # --- Extra distraction tables -------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id   INTEGER REFERENCES repurchase_periods(id) ON DELETE CASCADE,
            txn_date    TEXT NOT NULL,
            shares      INTEGER NOT NULL,
            price_usd   REAL NOT NULL
        );
        """
    )

    conn.commit()


# ----------------------------------------------------------------------------
# Seed synthetic data
# ----------------------------------------------------------------------------

def seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1. Insert two companies each with a programme – only Motorola is relevant.
    programmes = [
        ("Motorola", "2005–2008 $4 B buy-back", 4_000_000_000, "2005-05-18", "2008-05-31"),
        ("Acme Corp", "Generic 2020 programme", 1_500_000_000, "2020-01-01", "2022-12-31"),
    ]
    cur.executemany(
        """
        INSERT INTO repurchase_programs
            (company, program_name, authorised_usd, start_date, end_date)
        VALUES (?,?,?,?,?);
        """,
        programmes,
    )

    # Retrieve programme IDs so that we can FK correctly.
    cur.execute("SELECT id FROM repurchase_programs WHERE company='Motorola';")
    motorola_program_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM repurchase_programs WHERE company='Acme Corp';")
    acme_program_id = cur.fetchone()[0]

    # 2. Insert reporting periods for both programmes.
    period_rows = [
        # Motorola — the 3 periods we care about
        (motorola_program_id, "10/2/05 to 10/29/05", "2005-10-02", "2005-10-29"),
        (motorola_program_id, "10/30/05 to 11/26/05", "2005-10-30", "2005-11-26"),
        (motorola_program_id, "11/27/05 to 12/31/05", "2005-11-27", "2005-12-31"),

        # Some *decoy* periods for Acme Corp — not needed for the answer
        (acme_program_id, "Q1-2020", "2020-01-01", "2020-03-31"),
        (acme_program_id, "Q2-2020", "2020-04-01", "2020-06-30"),
    ]

    cur.executemany(
        """
        INSERT INTO repurchase_periods
            (program_id, label, start_date, end_date)
        VALUES (?,?,?,?);
        """,
        period_rows,
    )

    # Map label → period_id for convenience
    cur.execute("SELECT id, label FROM repurchase_periods;")
    label_to_id = {label: pid for pid, label in cur.fetchall()}

    # 3. Average prices for each period (Motorola & Acme)
    avg_price_rows = [
        (label_to_id["10/2/05 to 10/29/05"], 21.16),
        (label_to_id["10/30/05 to 11/26/05"], 22.59),
        (label_to_id["11/27/05 to 12/31/05"], 23.26),
        (label_to_id["Q1-2020"], 35.42),
        (label_to_id["Q2-2020"], 31.77),
    ]
    cur.executemany(
        "INSERT INTO period_avg_prices (period_id, avg_price_usd) VALUES (?,?);",
        avg_price_rows,
    )

    # 4. Remaining authorisation amounts
    remaining_rows = [
        (label_to_id["10/2/05 to 10/29/05"], 3_367_111_278),
        (label_to_id["10/30/05 to 11/26/05"], 3_257_373_024),
        (label_to_id["11/27/05 to 12/31/05"], 3_128_512_934),
        (label_to_id["Q1-2020"], 1_200_000_000),
        (label_to_id["Q2-2020"], 1_050_000_000),
    ]
    cur.executemany(
        "INSERT INTO period_remaining_authorisation (period_id, remaining_usd) VALUES (?,?);",
        remaining_rows,
    )

    # 5. (Optional) Generate a small amount of daily transaction noise data for Acme.
    acme_period_id = label_to_id["Q1-2020"]
    daily_rows = [
        (acme_period_id, "2020-01-15", 100_000, 36.10),
        (acme_period_id, "2020-02-10", 250_000, 34.80),
        (acme_period_id, "2020-03-05", 150_000, 35.00),
    ]
    cur.executemany(
        "INSERT INTO daily_transactions (period_id, txn_date, shares, price_usd) VALUES (?,?,?,?);",
        daily_rows,
    )

    conn.commit()


# ----------------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path to the SQLite db file to create")
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
