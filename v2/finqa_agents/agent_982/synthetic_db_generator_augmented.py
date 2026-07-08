import argparse
import sqlite3
from pathlib import Path

"""Synthetic DB Generator (Augmented Version)
This script constructs a more elaborate sqlite database that models
cash & cash-equivalent balances split across individual subsidiaries.
The information needed to answer the question (total foreign cash held
on 2008-09-27 and on 2007-09-29) is present, but now it has to be
aggregated across multiple foreign subsidiaries while ignoring domestic
ones and various distracting tables.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # -------------------- core schema -------------------- #
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS subsidiaries (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT NOT NULL,
            country       TEXT NOT NULL,
            is_foreign    INTEGER NOT NULL CHECK (is_foreign IN (0,1))
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_balances (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            subsidiary_id INTEGER NOT NULL,
            report_date   TEXT    NOT NULL,   -- ISO yyyy-mm-dd
            cash_eq_bln   REAL    NOT NULL,   -- in billions USD
            FOREIGN KEY(subsidiary_id) REFERENCES subsidiaries(id)
        );
        """
    )

    # -------------------- distraction schema -------------------- #
    # A table that looks relevant but is not actually needed.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency_fx_rates (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            date          TEXT NOT NULL,
            currency      TEXT NOT NULL,
            usd_rate      REAL NOT NULL
        );
        """
    )

    # Another distraction: derivative positions per subsidiary.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS derivative_positions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            subsidiary_id INTEGER NOT NULL,
            position_type TEXT NOT NULL,
            notional_bln  REAL NOT NULL,
            report_date   TEXT NOT NULL,
            FOREIGN KEY(subsidiary_id) REFERENCES subsidiaries(id)
        );
        """
    )

    conn.commit()


def seed_core_data(conn: sqlite3.Connection):
    """Insert subsidiaries and their cash balances (core + decoys)."""
    cur = conn.cursor()

    # -------------------- subsidiaries -------------------- #
    subs = [
        ("U.S. Operations", "United States", 0),
        ("Ireland Holdings", "Ireland", 1),
        ("Singapore Holdings", "Singapore", 1),
        ("Luxembourg Finance", "Luxembourg", 1),
        # An extra foreign subsidiary that *does not* hold any cash on the key dates
        ("Cayman Treasury", "Cayman Islands", 1),
    ]
    cur.executemany(
        "INSERT INTO subsidiaries (name, country, is_foreign) VALUES (?,?,?);",
        subs,
    )

    # Helper: map subsidiary name to id for FK inserts.
    cur.execute("SELECT id, name FROM subsidiaries;")
    name_to_id = {name: sid for sid, name in cur.fetchall()}

    # -------------------- cash balances -------------------- #
    cash_rows = [
        # 2008-09-27 balances
        (name_to_id["U.S. Operations"], "2008-09-27", 13.2),  # domestic decoy
        (name_to_id["Ireland Holdings"], "2008-09-27", 4.5),
        (name_to_id["Singapore Holdings"], "2008-09-27", 3.8),
        (name_to_id["Luxembourg Finance"], "2008-09-27", 3.0),
        # 2007-09-29 balances
        (name_to_id["U.S. Operations"], "2007-09-29", 9.0),  # domestic decoy
        (name_to_id["Ireland Holdings"], "2007-09-29", 2.5),
        (name_to_id["Singapore Holdings"], "2007-09-29", 2.0),
        (name_to_id["Luxembourg Finance"], "2007-09-29", 2.0),
        # Earlier year (decoy)
        (name_to_id["Ireland Holdings"], "2006-09-30", 1.2),
        (name_to_id["Singapore Holdings"], "2006-09-30", 1.1),
        (name_to_id["U.S. Operations"], "2006-09-30", 6.5),
    ]
    cur.executemany(
        """
        INSERT INTO cash_balances (subsidiary_id, report_date, cash_eq_bln)
        VALUES (?,?,?);
        """,
        cash_rows,
    )

    conn.commit()

    # -------------------- distraction data -------------------- #
    # Populate currency_fx_rates with some random but plausible numbers.
    fx_rows = [
        ("2008-09-27", "EUR", 1.44),
        ("2007-09-29", "EUR", 1.42),
        ("2008-09-27", "SGD", 0.70),
        ("2007-09-29", "SGD", 0.68),
    ]
    cur.executemany(
        "INSERT INTO currency_fx_rates (date, currency, usd_rate) VALUES (?,?,?);",
        fx_rows,
    )

    # Derivative positions (irrelevant)
    deriv_rows = [
        (name_to_id["Ireland Holdings"], "forward", 0.8, "2008-09-27"),
        (name_to_id["Singapore Holdings"], "swap", 1.2, "2008-09-27"),
        (name_to_id["U.S. Operations"], "option", 3.0, "2008-09-27"),
    ]
    cur.executemany(
        """
        INSERT INTO derivative_positions (subsidiary_id, position_type, notional_bln, report_date)
        VALUES (?,?,?,?);
        """,
        deriv_rows,
    )

    conn.commit()


def generate_database(db_path: str = DB_DEFAULT_PATH):
    # Ensure output directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    create_schema(conn)
    seed_core_data(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path to sqlite database file")
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
