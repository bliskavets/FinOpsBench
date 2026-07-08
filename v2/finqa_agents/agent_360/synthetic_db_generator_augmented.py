import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
This augmented database generator creates a richer ― and purposely noisier ― schema than
its minimal predecessor.  The goal is to make the retrieval path longer while still
retaining the core figures that lead to the correct answer.

Schema Overview
---------------
1. indices
   • id (PK)
   • name ― canonical name of the index / security
   • type ― broad classification (equity, sector-index, etc.)
   • region ― geographic region

2. index_aliases
   • alias ― alternate spelling / shorthand
   • index_id (FK → indices.id)

3. index_values_yearly
   • id (PK)
   • index_id (FK)
   • year
   • value ― year-end cumulative-return value (same unit as in the scenario)

4. index_values_quarterly   ← totally irrelevant for the current question but good noise
   • id (PK)
   • index_id (FK)
   • year
   • quarter (1-4)
   • value

5. currency_rates           ← additional distractor table
   • id (PK)
   • year
   • quarter
   • from_currency
   • to_currency
   • rate
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def connect(db_path: str) -> sqlite3.Connection:
    # Ensure directory exists if the user supplied a path with folders
    if os.path.dirname(db_path):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS currency_rates;
        DROP TABLE IF EXISTS index_values_quarterly;
        DROP TABLE IF EXISTS index_values_yearly;
        DROP TABLE IF EXISTS index_aliases;
        DROP TABLE IF EXISTS indices;

        CREATE TABLE indices (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            type    TEXT,
            region  TEXT
        );

        CREATE TABLE index_aliases (
            alias     TEXT UNIQUE NOT NULL,
            index_id  INTEGER NOT NULL,
            FOREIGN KEY(index_id) REFERENCES indices(id)
        );

        CREATE TABLE index_values_yearly (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id  INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            value     REAL NOT NULL,
            FOREIGN KEY(index_id) REFERENCES indices(id)
        );

        CREATE TABLE index_values_quarterly (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id  INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            quarter   INTEGER NOT NULL,
            value     REAL NOT NULL,
            FOREIGN KEY(index_id) REFERENCES indices(id)
        );

        CREATE TABLE currency_rates (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            quarter       INTEGER NOT NULL,
            from_currency TEXT NOT NULL,
            to_currency   TEXT NOT NULL,
            rate          REAL NOT NULL
        );
        """
    )
    conn.commit()


def _insert_indices_and_aliases(cur) -> Dict[str, int]:
    """Insert canonical index names and return a mapping of name → id."""
    indices_data: List[Tuple[str, str, str]] = [
        ("dow jones u.s. technology supersector index", "sector-index", "US"),
        ("apple inc.", "equity", "US"),
        ("s&p 500 index", "broad-index", "US"),
        ("s&p information technology index", "sector-index", "US"),
        ("nasdaq composite", "broad-index", "US"),  # noise
        ("FTSE 100", "broad-index", "UK"),            # noise
    ]

    name_to_id: Dict[str, int] = {}
    for name, _type, region in indices_data:
        cur.execute(
            "INSERT INTO indices (name, type, region) VALUES (?, ?, ?);",
            (name, _type, region),
        )
        name_to_id[name] = cur.lastrowid

    # Add a few aliases (lower/upper-case differences, abbreviations, etc.)
    alias_pairs = [
        ("DJUSTC", name_to_id["dow jones u.s. technology supersector index"]),
        ("Dow Jones US Tech Supersector", name_to_id["dow jones u.s. technology supersector index"]),
        ("Apple", name_to_id["apple inc."]),
        ("AAPL", name_to_id["apple inc."]),
        ("SP500", name_to_id["s&p 500 index"]),
        ("S&P500", name_to_id["s&p 500 index"]),
    ]
    cur.executemany(
        "INSERT INTO index_aliases (alias, index_id) VALUES (?, ?);",
        alias_pairs,
    )

    return name_to_id


def _populate_yearly_values(cur, name_to_id: Dict[str, int]):
    # Core data exact figures from the scenario – needed for the answer
    dj_values = [
        (2011, 100),
        (2012, 130),
        (2013, 137),
        (2014, 178),
        (2015, 177),
        (2016, 217),
    ]

    def expand_rows(index_id: int, value_list: List[Tuple[int, float]]):
        return [(index_id, yr, val) for yr, val in value_list]

    rows: List[Tuple[int, int, float]] = []
    rows.extend(expand_rows(name_to_id["dow jones u.s. technology supersector index"], dj_values))

    # Add other indices (some relevant, some noise)
    other_data = {
        "apple inc.": [(2011, 100), (2012, 166), (2013, 123), (2014, 183), (2015, 212), (2016, 213)],
        "s&p 500 index": [(2011, 100), (2012, 130), (2013, 155), (2014, 186), (2015, 185), (2016, 213)],
        "s&p information technology index": [(2011, 100), (2012, 132), (2013, 142), (2014, 183), (2015, 187), (2016, 230)],
        "nasdaq composite": [(2011, 100), (2012, 120), (2013, 155), (2014, 190), (2015, 195), (2016, 220)],
        "FTSE 100": [(2011, 100), (2012, 102), (2013, 110), (2014, 115), (2015, 118), (2016, 125)],
    }

    for index_name, value_list in other_data.items():
        rows.extend(expand_rows(name_to_id[index_name], value_list))

    cur.executemany(
        "INSERT INTO index_values_yearly (index_id, year, value) VALUES (?, ?, ?);",
        rows,
    )


def _populate_quarterly_values(cur, name_to_id: Dict[str, int]):
    # Totally fabricated quarterly values for noise – only a subset of indices
    import random

    quarterly_rows = []
    for index_name in ["dow jones u.s. technology supersector index", "nasdaq composite", "FTSE 100"]:
        idx_id = name_to_id[index_name]
        for year in range(2010, 2017):
            base = random.uniform(80, 150)  # not important numbers
            for q in range(1, 5):
                # Concoct some arbitrary drift
                value = round(base + random.uniform(-5, 5) + (year - 2010) * random.uniform(1, 3), 2)
                quarterly_rows.append((idx_id, year, q, value))

    cur.executemany(
        "INSERT INTO index_values_quarterly (index_id, year, quarter, value) VALUES (?, ?, ?, ?);",
        quarterly_rows,
    )


def _populate_currency_rates(cur):
    # Irrelevant currency FX rates to add extra noise
    import random

    rows = []
    for year in range(2010, 2017):
        for quarter in range(1, 5):
            rows.append((year, quarter, "USD", "EUR", round(random.uniform(0.8, 1.2), 4)))
            rows.append((year, quarter, "USD", "GBP", round(random.uniform(0.6, 0.9), 4)))
    cur.executemany(
        "INSERT INTO currency_rates (year, quarter, from_currency, to_currency, rate) VALUES (?, ?, ?, ?, ?);",
        rows,
    )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    name_to_id = _insert_indices_and_aliases(cur)
    _populate_yearly_values(cur, name_to_id)
    _populate_quarterly_values(cur, name_to_id)
    _populate_currency_rates(cur)
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    conn = connect(args.output)
    create_schema(conn)
    populate_data(conn)
    conn.close()
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
