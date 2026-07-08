import argparse
import os
import sqlite3
from datetime import datetime
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def _parse_date(date_str: str) -> Tuple[int, int, int]:
    """Convert a date like "december 31 2017" -> (2017, 12, 31)."""
    dt = datetime.strptime(date_str, "%B %d %Y")
    return dt.year, dt.month, dt.day


# -----------------------------------------------------------------------------
# Core generator
# -----------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Create a more elaborate synthetic finance SQLite database.

    Compared with the simple version, we normalise the schema into three tables
    (entities, dates, metrics) and add a fair amount of distracting /
    irrelevant data so that tool-using agents have to perform multi-hop
    reasoning to obtain the required information.
    """
    # (Re)start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK for safety (not strictly necessary for queries)
    cur.execute("PRAGMA foreign_keys = ON;")

    # ---------------------------------------------------------------------
    # Schema
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT               -- e.g. 'Company', 'Index', 'ETF'
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_text TEXT UNIQUE NOT NULL,  -- Original text e.g. 'december 31 2017'
            year INTEGER NOT NULL,
            month INTEGER NOT NULL,
            day INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_id INTEGER NOT NULL,
            entity_id INTEGER NOT NULL,
            metric_code TEXT NOT NULL,        -- e.g. 'cumulative_return', 'dividend_yield'
            value REAL NOT NULL,
            FOREIGN KEY (date_id)  REFERENCES dates(id),
            FOREIGN KEY (entity_id) REFERENCES entities(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate entities
    # ---------------------------------------------------------------------
    entities = [
        ("PMI", "Company"),
        ("S&P 500", "Index"),
        ("Peer Group", "Group"),
        # A handful of decoy entities
        ("Tesla", "Company"),
        ("Apple", "Company"),
        ("Total World ETF", "ETF"),
    ]
    cur.executemany("INSERT INTO entities (name, category) VALUES (?, ?);", entities)

    # ---------------------------------------------------------------------
    # Populate dates (relevant + decoys)
    # ---------------------------------------------------------------------
    date_strings: List[str] = [
        "december 31 2011",  # decoy – one year earlier
        "december 31 2012",
        "december 31 2013",
        "december 31 2014",
        "december 31 2015",
        "december 31 2016",
        "june 30 2017",      # mid-year decoy
        "december 31 2017",
        "december 31 2018",  # extra future year decoy
    ]

    date_rows = [(d, *_parse_date(d)) for d in date_strings]
    cur.executemany(
        "INSERT INTO dates (date_text, year, month, day) VALUES (?, ?, ?, ?);",
        date_rows,
    )

    # ---------------------------------------------------------------------
    # Utility maps for FK insertion
    # ---------------------------------------------------------------------
    cur.execute("SELECT id, name FROM entities;")
    entity_id_map = {name: eid for eid, name in cur.fetchall()}

    cur.execute("SELECT id, date_text FROM dates;")
    date_id_map = {txt: did for did, txt in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Insert cumulative return metrics for core entities (2012-2017)
    # ---------------------------------------------------------------------
    core_returns = [
        ("december 31 2012", "PMI", 100.0),
        ("december 31 2012", "Peer Group", 100.0),
        ("december 31 2012", "S&P 500", 100.0),
        ("december 31 2013", "PMI", 108.5),
        ("december 31 2013", "Peer Group", 122.8),
        ("december 31 2013", "S&P 500", 132.4),
        ("december 31 2014", "PMI", 106.2),
        ("december 31 2014", "Peer Group", 132.5),
        ("december 31 2014", "S&P 500", 150.5),
        ("december 31 2015", "PMI", 120.4),
        ("december 31 2015", "Peer Group", 143.5),
        ("december 31 2015", "S&P 500", 152.6),
        ("december 31 2016", "PMI", 130.8),
        ("december 31 2016", "Peer Group", 145.6),
        ("december 31 2016", "S&P 500", 170.8),
        ("december 31 2017", "PMI", 156.8),
        ("december 31 2017", "Peer Group", 172.7),
        ("december 31 2017", "S&P 500", 208.1),
    ]

    metric_rows = []
    for date_txt, entity_name, value in core_returns:
        metric_rows.append(
            (
                date_id_map[date_txt],
                entity_id_map[entity_name],
                "cumulative_return",
                value,
            )
        )

    # Add distracting cumulative returns for decoy entities & dates
    import random

    random.seed(42)
    decoy_entities = ["Tesla", "Apple", "Total World ETF"]
    decoy_dates = [
        "december 31 2011",
        "december 31 2012",
        "december 31 2013",
        "december 31 2014",
        "december 31 2015",
        "december 31 2016",
        "june 30 2017",
        "december 31 2017",
        "december 31 2018",
    ]

    for d in decoy_dates:
        for ent in decoy_entities:
            # fabricate plausible but irrelevant numbers between 80 and 300
            val = round(random.uniform(80, 300), 1)
            metric_rows.append(
                (
                    date_id_map[d],
                    entity_id_map[ent],
                    "cumulative_return",
                    val,
                )
            )

    # Insert dividend_yield decoys for all entities / dates (extra noise)
    for d in decoy_dates:
        for ent in entity_id_map.keys():
            dy = round(random.uniform(0.5, 6.0), 2)
            metric_rows.append(
                (
                    date_id_map[d],
                    entity_id_map[ent],
                    "dividend_yield",
                    dy,
                )
            )

    cur.executemany(
        "INSERT INTO metrics (date_id, entity_id, metric_code, value) VALUES (?, ?, ?, ?);",
        metric_rows,
    )

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# CLI entry point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
