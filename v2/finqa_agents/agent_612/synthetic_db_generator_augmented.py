import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator.

Compared with the basic version, the schema here purposefully introduces:
1. Multiple fact tables (yearly, monthly, daily) so that an agent has to pick
   the correct abstraction level.
2. Multiple metrics per commodity (average, high, low) stored in the same fact
   table – this forces an extra filtering hop on the metric column.
3. Additional commodities and years that are irrelevant to the final answer,
   thereby increasing the search space and the likelihood of distraction.

The DB still contains a consistent path to obtain the yearly average price for
WTI Oil and Natural Gas in 2017, which is required to answer the question.
"""

# ----------------------------------------------------------------------------
# Helper data ----------------------------------------------------------------
# ----------------------------------------------------------------------------
YEARS = list(range(2015, 2020))  # 2015–2019 inclusive
MONTHS = list(range(1, 13))

PRIMARY_COMMODITIES = [
    ("Brent Oil", "Crude Oil", "$/bbl"),
    ("WTI Oil", "Crude Oil", "$/bbl"),
    ("Natural Gas", "Gas", "$/mmbtu"),
]

# Noise commodities (to enlarge the schema and add distractors)
NOISE_COMMODITIES = [
    ("Coal", "Solid Fuel", "$/tonne"),
    ("Uranium", "Nuclear Fuel", "$/lb"),
    ("Electricity", "Energy", "$ /MWh"),
    ("Ethanol", "Biofuel", "$/gallon"),
]

# Yearly average prices needed for the ground-truth path (subset of 2017)
GROUND_TRUTH_PRICES = {
    ("WTI Oil", 2017, "average"): 50.80,
    ("Natural Gas", 2017, "average"): 2.99,
    # We also keep the other metrics for completeness
    ("WTI Oil", 2017, "high"): 55.00,
    ("WTI Oil", 2017, "low"): 42.00,
    ("Natural Gas", 2017, "high"): 3.65,
    ("Natural Gas", 2017, "low"): 2.50,
}

# Additional (random) yearly prices for noise commodities & other years
random.seed(42)

def random_price(base: float, variation: float = 0.25) -> float:
    return round(base * (1 + random.uniform(-variation, variation)), 2)

# ----------------------------------------------------------------------------
# Schema creation -------------------------------------------------------------
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop if exist for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS prices_daily;
        DROP TABLE IF EXISTS prices_monthly;
        DROP TABLE IF EXISTS prices_yearly;
        DROP TABLE IF EXISTS commodity_units;
        DROP TABLE IF EXISTS commodities;
        """
    )

    # Dimension table – commodities
    cur.execute(
        """
        CREATE TABLE commodities (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT NOT NULL UNIQUE,
            category  TEXT
        );
        """
    )

    # Separating units into their own table adds one more join hop
    cur.execute(
        """
        CREATE TABLE commodity_units (
            commodity_id  INTEGER PRIMARY KEY,
            unit          TEXT NOT NULL,
            FOREIGN KEY (commodity_id) REFERENCES commodities(id)
        );
        """
    )

    # Fact table – yearly (supports multiple metrics)
    cur.execute(
        """
        CREATE TABLE prices_yearly (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            commodity_id  INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            metric        TEXT NOT NULL,   -- e.g. average, high, low
            value         REAL NOT NULL,
            FOREIGN KEY (commodity_id) REFERENCES commodities(id)
        );
        """
    )

    # Additional fact tables to increase complexity (not strictly needed for path)
    cur.execute(
        """
        CREATE TABLE prices_monthly (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            commodity_id  INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            month         INTEGER NOT NULL,
            average_price REAL NOT NULL,
            FOREIGN KEY (commodity_id) REFERENCES commodities(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE prices_daily (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            commodity_id  INTEGER NOT NULL,
            date          TEXT NOT NULL,   -- ISO date YYYY-MM-DD
            price         REAL NOT NULL,
            FOREIGN KEY (commodity_id) REFERENCES commodities(id)
        );
        """
    )

    conn.commit()

# ----------------------------------------------------------------------------
# Data population -------------------------------------------------------------
# ----------------------------------------------------------------------------

def populate_commodities(conn: sqlite3.Connection):
    cur = conn.cursor()

    all_comms = PRIMARY_COMMODITIES + NOISE_COMMODITIES
    for name, category, unit in all_comms:
        cur.execute("INSERT INTO commodities(name, category) VALUES (?, ?)", (name, category))
        comm_id = cur.lastrowid
        cur.execute("INSERT INTO commodity_units(commodity_id, unit) VALUES (?, ?)", (comm_id, unit))

    conn.commit()


def commodity_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM commodities WHERE name = ?", (name,))
    row = cur.fetchone()
    if not row:
        raise ValueError(f"Commodity '{name}' not found")
    return row[0]


def populate_yearly_prices(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the ground-truth rows first (they must overwrite any duplicates)
    for (name, year, metric), value in GROUND_TRUTH_PRICES.items():
        cur.execute(
            """
            INSERT INTO prices_yearly(commodity_id, year, metric, value)
            VALUES (?, ?, ?, ?)
            """,
            (commodity_id(conn, name), year, metric, value),
        )

    # Populate additional noise data
    for name, *_ in PRIMARY_COMMODITIES + NOISE_COMMODITIES:
        cid = commodity_id(conn, name)
        for year in YEARS:
            if (name, year, "average") in GROUND_TRUTH_PRICES:
                # Skip the rows we have already inserted to avoid duplicates
                continue
            # Generate pseudo-realistic averages with noise
            base = {
                "Brent Oil": 60,
                "WTI Oil": 55,
                "Natural Gas": 3,
                "Coal": 80,
                "Uranium": 25,
                "Electricity": 40,
                "Ethanol": 1.8,
            }.get(name, 10)
            avg_price = random_price(base)
            high_price = round(avg_price * 1.2, 2)
            low_price = round(avg_price * 0.8, 2)

            for metric, value in (("average", avg_price), ("high", high_price), ("low", low_price)):
                cur.execute(
                    """
                    INSERT INTO prices_yearly(commodity_id, year, metric, value)
                    VALUES (?, ?, ?, ?)
                    """,
                    (cid, year, metric, value),
                )
    conn.commit()


def populate_monthly_and_daily(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Only fill with random noise; not required for the correct path.
    for name, *_ in PRIMARY_COMMODITIES + NOISE_COMMODITIES:
        cid = commodity_id(conn, name)
        for year in YEARS:
            for month in MONTHS:
                avg_price = random_price(50)  # arbitrary base
                cur.execute(
                    "INSERT INTO prices_monthly(commodity_id, year, month, average_price) VALUES (?, ?, ?, ?)",
                    (cid, year, month, avg_price),
                )

                # Pick one day (15th) to generate daily price noise
                date_str = f"{year}-{month:02d}-15"
                cur.execute(
                    "INSERT INTO prices_daily(commodity_id, date, price) VALUES (?, ?, ?)",
                    (cid, date_str, avg_price + random.uniform(-5, 5)),
                )
    conn.commit()

# ----------------------------------------------------------------------------
# Main entry-point ------------------------------------------------------------
# ----------------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_commodities(conn)
        populate_yearly_prices(conn)
        populate_monthly_and_daily(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented sqlite DB will be created",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
    print(f"Augmented synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()
