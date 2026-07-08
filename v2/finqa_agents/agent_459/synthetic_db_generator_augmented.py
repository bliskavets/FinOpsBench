import argparse
import random
import sqlite3
from datetime import datetime
from pathlib import Path


# -----------------------------------------------------------------------------
# Helper utilities
# -----------------------------------------------------------------------------

def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    return sqlite3.connect(db_path)


def init_schema(conn: sqlite3.Connection):
    """Create a richer schema than the simple version to increase environment complexity."""
    cur = conn.cursor()

    # Drop existing objects so the script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS quarterly_values;
        DROP TABLE IF EXISTS investment_values;
        DROP TABLE IF EXISTS investments;
        DROP TABLE IF EXISTS yearly_dividends;
        DROP TABLE IF EXISTS entities;
        """
    )

    # Core entity table
    cur.execute(
        """
        CREATE TABLE entities (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL UNIQUE,
            entity_type  TEXT CHECK( entity_type IN ('Company', 'Index') ) NOT NULL
        );
        """
    )

    # Baseline investment table.  One entity MAY have several baseline experiments, but
    # in our scenario there is exactly one with base_amount = 100 and base_date = '2005-12-31'.
    cur.execute(
        """
        CREATE TABLE investments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id   INTEGER NOT NULL,
            base_date   TEXT    NOT NULL,
            base_amount REAL    NOT NULL,
            notes       TEXT,
            FOREIGN KEY(entity_id) REFERENCES entities(id)
        );
        """
    )

    # Year-end values for each investment (this is the table we need for the answer)
    cur.execute(
        """
        CREATE TABLE investment_values (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            investment_id INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            value         REAL    NOT NULL,
            UNIQUE(investment_id, year),
            FOREIGN KEY(investment_id) REFERENCES investments(id)
        );
        """
    )

    # Extra tables – purely noise / distraction for the agent ---------------------------------
    cur.execute(
        """
        CREATE TABLE quarterly_values (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            investment_id INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            quarter       INTEGER CHECK(quarter BETWEEN 1 AND 4) NOT NULL,
            value         REAL NOT NULL,
            FOREIGN KEY(investment_id) REFERENCES investments(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE yearly_dividends (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            dividend    REAL,
            FOREIGN KEY(entity_id) REFERENCES entities(id)
        );
        """
    )

    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    """Insert the rows necessary to compute the Masco cumulative return."""
    cur = conn.cursor()

    # ------------ 1. Insert entities -----------------------------------------------------------
    entities = [
        ("Masco", "Company"),
        ("S&P 500 Index", "Index"),
        ("S&P Industrials Index", "Index"),
        ("S&P Consumer Durables & Apparel Index", "Index"),
        # Some extra noisy entities to make the environment less trivial
        ("ABC Corp", "Company"),
        ("XYZ Holdings", "Company"),
        ("QRS Global Index", "Index"),
    ]
    cur.executemany("INSERT INTO entities (name, entity_type) VALUES (?, ?);", entities)

    # Resolve entity_id mapping for convenience
    cur.execute("SELECT id, name FROM entities;")
    entity_id_map = {name: eid for eid, name in cur.fetchall()}

    # ------------ 2. Insert baseline investments ---------------------------------------------
    base_date = "2005-12-31"
    baseline_records = []
    for name in entity_id_map.keys():
        baseline_records.append((entity_id_map[name], base_date, 100.0, "Baseline $100 investment"))
    cur.executemany(
        """
        INSERT INTO investments (entity_id, base_date, base_amount, notes)
        VALUES (?, ?, ?, ?);
        """,
        baseline_records,
    )

    # Map investment_id
    cur.execute(
        """
        SELECT investments.id, entities.name
        FROM investments JOIN entities ON investments.entity_id = entities.id
        WHERE base_date = ? AND base_amount = 100.0;
        """,
        (base_date,),
    )
    investment_id_map = {name: iid for iid, name in cur.fetchall()}

    # ------------ 3. Insert year-end values ----------------------------------------------------
    masco_values = {
        2005: 100.00,
        2006: 101.79,
        2007: 76.74,
        2008: 42.81,
        2009: 54.89,
        2010: 51.51,
    }
    index_sp500_values = {
        2005: 100.00,
        2006: 115.61,
        2007: 121.95,
        2008: 77.38,
        2009: 97.44,
        2010: 111.89,
    }
    index_industrial_values = {
        2005: 100.00,
        2006: 113.16,
        2007: 126.72,
        2008: 76.79,
        2009: 92.30,
        2010: 116.64,
    }
    index_consumer_values = {
        2005: 100.00,
        2006: 106.16,
        2007: 84.50,
        2008: 56.13,
        2009: 76.51,
        2010: 99.87,
    }

    # Noisy synthetic value generator function
    def random_walk(start=100.0):
        val = start
        for yr in range(2005, 2011):
            yield yr, round(val, 2)
            val += random.uniform(-25, 25)
            val = max(val, 10)

    value_payload = []
    # Insert the truthful data first
    for year, value in masco_values.items():
        value_payload.append((investment_id_map["Masco"], year, value))
    for year, value in index_sp500_values.items():
        value_payload.append((investment_id_map["S&P 500 Index"], year, value))
    for year, value in index_industrial_values.items():
        value_payload.append((investment_id_map["S&P Industrials Index"], year, value))
    for year, value in index_consumer_values.items():
        value_payload.append((investment_id_map["S&P Consumer Durables & Apparel Index"], year, value))

    # Add noisy/random values for extra entities
    for noisy_name in ["ABC Corp", "XYZ Holdings", "QRS Global Index"]:
        for year, value in random_walk():
            value_payload.append((investment_id_map[noisy_name], year, value))

    cur.executemany(
        """
        INSERT INTO investment_values (investment_id, year, value) VALUES (?, ?, ?);
        """,
        value_payload,
    )

    # ------------ 4. Populate distraction tables ---------------------------------------------
    # Random quarterly values for the noise entities and even for Masco (not required)
    quarterly_payload = []
    for name in entity_id_map.keys():
        iid = investment_id_map[name]
        for year in range(2005, 2011):
            val = 100.0
            for q in range(1, 5):
                val += random.uniform(-10, 10)
                quarterly_payload.append((iid, year, q, round(max(val, 5), 2)))
    cur.executemany(
        """
        INSERT INTO quarterly_values (investment_id, year, quarter, value)
        VALUES (?, ?, ?, ?);
        """,
        quarterly_payload,
    )

    # Random dividend data (unused)
    dividend_payload = []
    for name in entity_id_map.keys():
        eid = entity_id_map[name]
        for year in range(2005, 2011):
            dividend_payload.append((eid, year, round(random.uniform(0, 5), 2)))
    cur.executemany(
        "INSERT INTO yearly_dividends (entity_id, year, dividend) VALUES (?, ?, ?);",
        dividend_payload,
    )

    conn.commit()


# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for the scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    conn = create_connection(str(db_path))
    try:
        init_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
