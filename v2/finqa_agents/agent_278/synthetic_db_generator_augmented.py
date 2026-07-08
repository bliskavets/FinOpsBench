import argparse
import sqlite3
import random
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic data that is faithful to the narrative
# ---------------------------------------------------------------------------

COUNTRIES: List[str] = [
    "united kingdom",
    "canada",
    "australia",
    "netherlands",
    "germany",
    # add a few unrelated countries to increase noise
    "japan",
    "belgium",
    "france",
]

# Per-country cross-border outstandings (in millions)
# Data are only strictly accurate for the 5 narrative countries. Others are decoys.
CROSS_BORDER_DATA: List[Tuple[str, int, float]] = [
    # 2005
    ("united kingdom", 2005, 2696.0),
    ("canada", 2005, 1463.0),
    ("australia", 2005, 1441.0),
    ("netherlands", 2005, 992.0),
    ("germany", 2005, 4217.0),
    # decoys 2005
    ("japan", 2005, 930.0),
    ("belgium", 2005, 930.0),

    # 2006
    ("united kingdom", 2006, 5531.0),
    ("canada", 2006, 2014.0),
    ("australia", 2006, 1519.0),
    ("netherlands", 2006, 2014.0),
    ("germany", 2006, 2696.0),
    # decoys 2006
    ("japan", 2006, 875.0),
    ("belgium", 2006, 640.0),

    # 2007
    ("united kingdom", 2007, 5951.0),
    ("canada", 2007, 4565.0),
    ("australia", 2007, 3567.0),
    ("netherlands", 2007, 2014.0),
    ("germany", 2007, 2944.0),
    # decoys 2007
    ("japan", 2007, 1020.0),
    ("france", 2007, 1100.0),
]

# KPI values – the ones relevant to the task plus a handful of distractions
FINANCIAL_KPIS: List[Tuple[int, str, str, float]] = [
    # year, category, name, value
    (2005, "cross_border", "total_outstandings", 10809.0),
    (2006, "cross_border", "total_outstandings", 9746.0),
    (2007, "cross_border", "total_outstandings", 17027.0),

    (2005, "cross_border", "pct_of_total_assets", 11.0),
    (2006, "cross_border", "pct_of_total_assets", 9.0),
    (2007, "cross_border", "pct_of_total_assets", 12.0),

    # Some unrelated KPIs to increase the search space
    (2005, "capital", "tier1_ratio", 11.8),
    (2006, "capital", "tier1_ratio", 12.2),
    (2007, "capital", "tier1_ratio", 11.5),
]

# Extra years with entirely irrelevant data (noise)
for yr in [2004, 2008]:
    FINANCIAL_KPIS.append((yr, "cross_border", "total_outstandings", random.uniform(7000, 15000)))
    FINANCIAL_KPIS.append((yr, "cross_border", "pct_of_total_assets", random.uniform(5, 15)))
    FINANCIAL_KPIS.append((yr, "capital", "tier1_ratio", random.uniform(10, 14)))


# ---------------------------------------------------------------------------
# Schema creation helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Country reference table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS countries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Cross-border outstanding amounts by country & year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cross_border_outstandings (
            country_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(country_id) REFERENCES countries(id),
            UNIQUE(country_id, year)
        );
        """
    )

    # Generic financial KPI storage table (wide applicability & noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_kpis (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            name TEXT NOT NULL,
            value REAL NOT NULL,
            UNIQUE(year, category, name)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def populate_countries(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO countries(name) VALUES (?);", [(c,) for c in COUNTRIES])
    conn.commit()


def _country_id_lookup(conn: sqlite3.Connection, country_name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM countries WHERE name = ?;", (country_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Country '{country_name}' missing from countries table.")
    return row[0]


def populate_cross_border(conn: sqlite3.Connection):
    cur = conn.cursor()
    rows_to_insert: List[Tuple[int, int, float]] = []
    for country, year, amount in CROSS_BORDER_DATA:
        cid = _country_id_lookup(conn, country)
        rows_to_insert.append((cid, year, amount))
    cur.executemany(
        "INSERT OR REPLACE INTO cross_border_outstandings(country_id, year, amount_millions) VALUES (?,?,?);",
        rows_to_insert,
    )
    conn.commit()


def populate_kpis(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO financial_kpis(year, category, name, value) VALUES (?,?,?,?);",
        FINANCIAL_KPIS,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target sqlite file (will be overwritten)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    create_schema(conn)
    populate_countries(conn)
    populate_cross_border(conn)
    populate_kpis(conn)
    conn.close()


if __name__ == "__main__":
    main()
