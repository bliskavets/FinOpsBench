import argparse
import sqlite3
import os
import random
import itertools

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This script creates a **more complex** SQLite database than the minimal version.
The goal is to make the retrieval path to the required information longer and to
introduce distracting information while still preserving the data necessary to
answer the question:

    "by what percentage did effects of foreign operations including foreign tax credits increase from 2004 to 2006?"

Schema overview (only the parts relevant for our task are documented – there are
extra filler tables/rows added for noise):

1. years
   - id INTEGER PK
   - year INTEGER UNIQUE

2. effect_types
   - id INTEGER PK
   - code TEXT UNIQUE                -- e.g. "effects_foreign_ops_tax_credits"
   - description TEXT

3. effect_values
   - effect_type_id INTEGER FK -> effect_types(id)
   - year_id       INTEGER FK -> years(id)
   - metric        TEXT                 -- e.g. "annual", "quarterly_Q1" (noise)
   - value         REAL
   - PRIMARY KEY (effect_type_id, year_id, metric)

Additional *decoy* tables are added (`economy_indicators`, `company_segments`,
`quarterly_results`) but are not documented here – they are only there to make
the DB look more realistic and to potentially mislead naïve agents.
"""

def ensure_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def create_conn(path: str):
    ensure_dir(path)
    return sqlite3.connect(path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core tables -----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS effect_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT NOT NULL UNIQUE,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS effect_values (
            effect_type_id INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            metric        TEXT NOT NULL,
            value         REAL NOT NULL,
            PRIMARY KEY (effect_type_id, year_id, metric),
            FOREIGN KEY (effect_type_id) REFERENCES effect_types(id),
            FOREIGN KEY (year_id)       REFERENCES years(id)
        );
        """
    )

    # Decoy tables ----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS economy_indicators (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER,
            gdp    REAL,
            cpi    REAL,
            unemployment_rate REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_segments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            segment     TEXT,
            year        INTEGER,
            revenue     REAL,
            expenses    REAL
        );
        """
    )

    conn.commit()


def seed_core_data(conn: sqlite3.Connection):
    """Insert the years, main effect types and the required numerical values."""
    cur = conn.cursor()

    # Insert years (2003-2007 for a bit of noise)
    years = [2003, 2004, 2005, 2006, 2007]
    cur.executemany("INSERT OR IGNORE INTO years (year) VALUES (?)", [(y,) for y in years])

    # Map to obtain ids later
    cur.execute("SELECT id, year FROM years")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Effect types of interest + distractors
    effect_types_data = [
        ("effects_foreign_ops_tax_credits", "Effects of foreign operations including foreign tax credits"),
        ("statutory_us_income_tax_rate", "Statutory U.S. income tax rate"),
        ("state_local_income_taxes", "State and local income taxes net of federal effects"),
        # Distractors
        ("exploration_expenses", "Exploration expenses"),
        ("manufacturing_expenses", "Manufacturing expenses"),
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO effect_types (code, description) VALUES (?, ?)",
        effect_types_data,
    )

    # Fetch effect_type ids
    cur.execute("SELECT id, code FROM effect_types")
    type_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # True numbers we care about (metric = 'annual')
    true_rows = [
        (type_id_map["effects_foreign_ops_tax_credits"], year_id_map[2004], "annual", 0.5),
        (type_id_map["effects_foreign_ops_tax_credits"], year_id_map[2005], "annual", -0.8),
        (type_id_map["effects_foreign_ops_tax_credits"], year_id_map[2006], "annual", 9.9),
        (type_id_map["statutory_us_income_tax_rate"],    year_id_map[2004], "annual", 35.0),
        (type_id_map["statutory_us_income_tax_rate"],    year_id_map[2005], "annual", 35.0),
        (type_id_map["statutory_us_income_tax_rate"],    year_id_map[2006], "annual", 35.0),
        (type_id_map["state_local_income_taxes"],        year_id_map[2004], "annual", 1.6),
        (type_id_map["state_local_income_taxes"],        year_id_map[2005], "annual", 2.5),
        (type_id_map["state_local_income_taxes"],        year_id_map[2006], "annual", 1.9),
    ]

    # Generate decoy quarterly metrics for each effect_type/year pair
    decoy_rows = []
    quarters = ["quarterly_Q1", "quarterly_Q2", "quarterly_Q3", "quarterly_Q4"]
    random.seed(42)
    for et_code, et_desc in effect_types_data:
        for yr in years:
            # Skip adding quarterly rows for years beyond data interest randomly to vary noise
            if random.random() < 0.5:
                continue
            for q in quarters:
                value = round(random.uniform(-10, 50), 2)
                decoy_rows.append((type_id_map[et_code], year_id_map[yr], q, value))

    cur.executemany(
        "INSERT OR IGNORE INTO effect_values (effect_type_id, year_id, metric, value) VALUES (?, ?, ?, ?)",
        true_rows + decoy_rows,
    )

    conn.commit()


def seed_decoy_tables(conn: sqlite3.Connection):
    """Populate unrelated tables with random data to increase DB size/complexity."""
    cur = conn.cursor()

    # economy_indicators
    for yr in range(2000, 2008):
        gdp = round(random.uniform(10000, 20000), 2)
        cpi = round(random.uniform(1.0, 5.0), 2)
        unemployment = round(random.uniform(3.0, 10.0), 2)
        cur.execute(
            "INSERT OR IGNORE INTO economy_indicators (year, gdp, cpi, unemployment_rate) VALUES (?, ?, ?, ?)",
            (yr, gdp, cpi, unemployment),
        )

    # company_segments
    segments = ["E&P", "RM&T", "Chemicals", "Corporate"]
    for yr, seg in itertools.product(range(2003, 2008), segments):
        revenue = round(random.uniform(500, 5000), 2)
        expenses = round(random.uniform(300, 4000), 2)
        cur.execute(
            "INSERT OR IGNORE INTO company_segments (segment, year, revenue, expenses) VALUES (?, ?, ?, ?)",
            (seg, yr, revenue, expenses),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_conn(args.output)
    create_schema(conn)
    seed_core_data(conn)
    seed_decoy_tables(conn)
    conn.close()

    print(f"Augmented synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()