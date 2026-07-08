import argparse
import os
import random
import sqlite3

"""
synthetic_db_generator_augmented.py
----------------------------------
A richer, more deceptive SQLite database generator for the finance scenario.  
The schema is intentionally split across multiple tables so that reaching the
required numbers takes more hops.  Extra (irrelevant) data are inserted to
provide potential distractions for an agentic model.

Schema
======
1. instruments
    id          INTEGER PRIMARY KEY
    name        TEXT            -- e.g., "long-term debt excluding current portion"
    category    TEXT            -- e.g., "debt", "asset"

2. valuations
    id          INTEGER PRIMARY KEY
    instrument_id   INTEGER NOT NULL REFERENCES instruments(id)
    year            INTEGER NOT NULL           -- fiscal year (e.g., 2012)
    value_type      TEXT NOT NULL              -- "carrying" | "fair"
    amount          REAL NOT NULL              -- monetary amount in millions USD

3. hedges  (irrelevant noise)
    hedge_id    INTEGER PRIMARY KEY
    instrument_id INTEGER NOT NULL REFERENCES instruments(id)
    hedge_type  TEXT
    notional    REAL

4. interest_rates  (irrelevant noise)
    year        INTEGER PRIMARY KEY
    rate        REAL  -- synthetic annual interest rate

Only the combination of (instrument_id corresponding to long-term debt, value_type =
"carrying") for years 2011 and 2012 is actually required for the task.  Everything
else exists to increase the search space.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    return sqlite3.connect(db_path)


def init_schema(con: sqlite3.Connection):
    cur = con.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS interest_rates;
        DROP TABLE IF EXISTS hedges;
        DROP TABLE IF EXISTS valuations;
        DROP TABLE IF EXISTS instruments;

        CREATE TABLE instruments (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL
        );

        CREATE TABLE valuations (
            id INTEGER PRIMARY KEY,
            instrument_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            value_type TEXT NOT NULL CHECK (value_type IN ('carrying','fair')),
            amount REAL NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES instruments(id)
        );

        CREATE TABLE hedges (
            hedge_id INTEGER PRIMARY KEY,
            instrument_id INTEGER NOT NULL,
            hedge_type TEXT,
            notional REAL,
            FOREIGN KEY (instrument_id) REFERENCES instruments(id)
        );

        CREATE TABLE interest_rates (
            year INTEGER PRIMARY KEY,
            rate REAL
        );
        """
    )
    con.commit()


def populate_instruments(con: sqlite3.Connection) -> dict:
    """Insert a variety of financial instruments and return a mapping of name->id"""
    instruments = [
        ("cash and cash equivalents", "asset"),
        ("marketable securities", "asset"),
        ("accounts receivable", "asset"),
        ("long-term debt excluding current portion", "debt"),
        ("short-term borrowings", "debt"),
        ("derivative contracts", "derivative"),
    ]
    cur = con.cursor()
    cur.executemany("INSERT INTO instruments (name, category) VALUES (?,?);", instruments)
    con.commit()

    # Build mapping
    cur.execute("SELECT id, name FROM instruments;")
    return {name: _id for _id, name in cur.fetchall()}


def populate_valuations(con: sqlite3.Connection, instrument_map: dict):
    """Insert valuation rows for multiple instruments and years (2010-2013)."""
    cur = con.cursor()

    # True values for the instrument of interest (in millions USD)
    debt_id = instrument_map["long-term debt excluding current portion"]
    true_rows = [
        (debt_id, 2011, "carrying", 4484.0),
        (debt_id, 2011, "fair",     5002.0),
        (debt_id, 2012, "carrying", 4916.0),
        (debt_id, 2012, "fair",     5363.0),
    ]

    # Add a bit of irrelevant/history noise for other years & instruments
    noise_rows = []
    random.seed(42)
    for name, inst_id in instrument_map.items():
        for year in (2010, 2011, 2012, 2013):
            for vtype in ("carrying", "fair"):
                # Skip rows we already inserted as truth to avoid duplicates
                if (inst_id, year, vtype) in [(r[0], r[1], r[2]) for r in true_rows]:
                    continue
                # Generate a semi-plausible amount
                base = random.uniform(100, 6000)
                # Small deterministic variation across types/years
                amount = round(base * (1 + 0.02 * (year - 2011) + (0 if vtype == "carrying" else 0.05)), 2)
                noise_rows.append((inst_id, year, vtype, amount))

    cur.executemany(
        "INSERT INTO valuations (instrument_id, year, value_type, amount) VALUES (?,?,?,?);",
        true_rows + noise_rows,
    )
    con.commit()


def populate_hedges(con: sqlite3.Connection, instrument_map: dict):
    """Insert irrelevant hedge data to create further distraction."""
    cur = con.cursor()
    hedge_types = ["interest-rate swap", "currency swap", "fair value hedge", "cash flow hedge"]
    for inst_name, inst_id in instrument_map.items():
        for _ in range(2):
            cur.execute(
                "INSERT INTO hedges (instrument_id, hedge_type, notional) VALUES (?,?,?);",
                (inst_id, random.choice(hedge_types), round(random.uniform(50, 5000), 2))
            )
    con.commit()


def populate_interest_rates(con: sqlite3.Connection):
    cur = con.cursor()
    for year in range(2010, 2014):
        rate = round(0.5 + (year - 2010) * 0.25 + random.uniform(-0.1, 0.1), 3)
        cur.execute("INSERT INTO interest_rates (year, rate) VALUES (?,?);", (year, rate))
    con.commit()


def main(db_output: str):
    con = create_connection(db_output)
    try:
        init_schema(con)
        instrument_map = populate_instruments(con)
        populate_valuations(con, instrument_map)
        populate_hedges(con, instrument_map)
        populate_interest_rates(con)
    finally:
        con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)
