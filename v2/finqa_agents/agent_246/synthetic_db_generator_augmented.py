import argparse
import os
import random
import sqlite3
from typing import Dict, List, Tuple

# --------------------------------------------------------------------------------------
# Synthetic **augmented** database generator
# --------------------------------------------------------------------------------------
# Compared with the simple version, we split the information across multiple tables and
# seed a variety of "distractor" records (extra segments, fiscal years, currencies, etc.)
# to make the data-retrieval path longer and noisier for an autonomous agent.
# --------------------------------------------------------------------------------------

# Core facts that are **relevant** to the target question
KEY_FISCAL_YEAR = 2006

SEGMENT_SALES_2006: Dict[str, int] = {
    "consumer foods": 6504,
    "food and ingredients": 3189,  # <-- target
    "trading and merchandising": 1186,
    "international foods": 603,
    "total": 11482,                # <-- total for 2006
}

# Irrelevant but realistic extra data to confuse an agent --------------------------------
EXTRA_SEGMENTS: List[str] = [
    "pet foods",
    "beverages",
    "logistics services",
    "packaging",
    "agri-services",
]

EXTRA_FISCAL_YEARS: List[int] = list(range(2000, 2024))  # many years – only some populated
EXTRA_CURRENCIES: List[Tuple[str, str, float]] = [  # code, symbol, rate_to_usd
    ("USD", "$", 1.0),
    ("EUR", "€", 1.12),
    ("JPY", "¥", 0.0091),
]


# --------------------------------------------------------------------------------------
# Schema helpers
# --------------------------------------------------------------------------------------
SCHEMA_STATEMENTS = [
    # lookup tables
    """
    CREATE TABLE currencies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        symbol TEXT NOT NULL,
        usd_rate REAL NOT NULL  -- multiplying by this converts *from* the currency into USD
    );
    """,
    """
    CREATE TABLE fiscal_years (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER UNIQUE NOT NULL
    );
    """,
    """
    CREATE TABLE segments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        category TEXT  -- free-form, not used for the answer
    );
    """,
    # fact table
    """
    CREATE TABLE sales_figures (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fiscal_year_id INTEGER NOT NULL,
        segment_id INTEGER NOT NULL,
        currency_id INTEGER NOT NULL,
        net_sales_millions REAL NOT NULL,
        FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id),
        FOREIGN KEY (segment_id)     REFERENCES segments(id),
        FOREIGN KEY (currency_id)    REFERENCES currencies(id)
    );
    """,
]


# --------------------------------------------------------------------------------------
# Build DB
# --------------------------------------------------------------------------------------

def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    for stmt in SCHEMA_STATEMENTS:
        cur.execute(stmt)

    # ------------------------------------------------------------------
    # Populate lookup tables
    # ------------------------------------------------------------------
    for code, symbol, rate in EXTRA_CURRENCIES:
        cur.execute(
            "INSERT INTO currencies (code, symbol, usd_rate) VALUES (?, ?, ?)",
            (code, symbol, rate),
        )

    for year in EXTRA_FISCAL_YEARS:
        cur.execute(
            "INSERT INTO fiscal_years (year) VALUES (?) ON CONFLICT(year) DO NOTHING",
            (year,),
        )

    # core & extra segments
    for seg in list(SEGMENT_SALES_2006.keys()) + EXTRA_SEGMENTS:
        category = random.choice(["retail", "wholesale", "services", "manufacturing"])
        cur.execute(
            "INSERT INTO segments (name, category) VALUES (?, ?) ON CONFLICT(name) DO NOTHING",
            (seg, category),
        )

    # ------------------------------------------------------------------
    # Insert factual 2006 numbers (currency = USD)
    # ------------------------------------------------------------------
    cur.execute("SELECT id FROM currencies WHERE code = 'USD'")
    usd_currency_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM fiscal_years WHERE year = ?", (KEY_FISCAL_YEAR,))
    fy_2006_id = cur.fetchone()[0]

    for seg_name, sales in SEGMENT_SALES_2006.items():
        cur.execute("SELECT id FROM segments WHERE name = ?", (seg_name,))
        seg_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO sales_figures (fiscal_year_id, segment_id, currency_id, net_sales_millions) "
            "VALUES (?, ?, ?, ?)",
            (fy_2006_id, seg_id, usd_currency_id, sales),
        )

    # ------------------------------------------------------------------
    # Seed many random, irrelevant sales figures to increase noise
    # ------------------------------------------------------------------
    cur.execute("SELECT id FROM currencies WHERE code != 'USD'")
    non_usd_currency_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT id FROM segments WHERE name NOT IN (?,?,?,?,?)",
                tuple(SEGMENT_SALES_2006.keys()))
    extra_segment_ids = [row[0] for row in cur.fetchall()]

    fiscal_year_ids = {
        y: cur.execute("SELECT id FROM fiscal_years WHERE year = ?", (y,)).fetchone()[0]
        for y in EXTRA_FISCAL_YEARS
    }

    for seg_id in extra_segment_ids:
        for year in random.sample(EXTRA_FISCAL_YEARS, 15):  # random 15 years per segment
            fy_id = fiscal_year_ids[year]
            cur.execute(
                "INSERT INTO sales_figures (fiscal_year_id, segment_id, currency_id, net_sales_millions) "
                "VALUES (?, ?, ?, ?)",
                (
                    fy_id,
                    seg_id,
                    random.choice(non_usd_currency_ids),
                    random.randint(50, 9000),
                ),
            )

    conn.commit()
    conn.close()


# --------------------------------------------------------------------------------------
# CLI entrypoint
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to output SQLite database file",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()