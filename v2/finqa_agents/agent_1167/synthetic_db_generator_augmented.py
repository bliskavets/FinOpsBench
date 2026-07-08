import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

###########################################################################
# Helper data to populate the database                                    #
###########################################################################

# Core entities we genuinely need for the task at hand -------------------
REQUIRED_ENTITIES: List[Tuple[str, str]] = [
    # (canonical_name, type)
    ("united parcel service inc.", "company"),
    ("standard & poor's 500 index", "index"),
]

# A handful of additional (distractor) entities ---------------------------
DISTRACTOR_ENTITIES: List[Tuple[str, str]] = [
    ("dow jones transportation average", "index"),
    ("federal express corporation", "company"),
    ("nasdaq composite index", "index"),
    ("spdr s&p 500 etf trust", "etf"),
]

ALL_ENTITIES: List[Tuple[str, str]] = REQUIRED_ENTITIES + DISTRACTOR_ENTITIES

# Aliases (synonyms, abbreviations, misspellings, etc.) -------------------
ALIASES: List[Tuple[str, str]] = [
    ("united parcel service inc.", "united parcel service"),
    ("united parcel service inc.", "ups"),
    ("united parcel service inc.", "ups class b"),
    ("standard & poor's 500 index", "s&p 500"),
    ("standard & poor's 500 index", "spx"),
    ("standard & poor's 500 index", "standard and poors 500 index"),
    ("dow jones transportation average", "djta"),
    ("nasdaq composite index", "nasdaq"),
]

# Performance data rows: (entity_name, iso_date, cumulative_value) --------
PERF_DATA: List[Tuple[str, str, float]] = [
    # UPS
    ("united parcel service inc.", "2011-12-31", 100.00),
    ("united parcel service inc.", "2012-12-31", 103.84),
    ("united parcel service inc.", "2013-12-31", 152.16),
    ("united parcel service inc.", "2014-12-31", 165.35),
    ("united parcel service inc.", "2015-12-31", 154.61),
    ("united parcel service inc.", "2016-12-31", 189.72),

    # S&P 500
    ("standard & poor's 500 index", "2011-12-31", 100.00),
    ("standard & poor's 500 index", "2012-12-31", 115.99),
    ("standard & poor's 500 index", "2013-12-31", 153.54),
    ("standard & poor's 500 index", "2014-12-31", 174.54),
    ("standard & poor's 500 index", "2015-12-31", 176.94),
    ("standard & poor's 500 index", "2016-12-31", 198.09),

    # Dow Jones Transportation Average (distractor)
    ("dow jones transportation average", "2011-12-31", 100.00),
    ("dow jones transportation average", "2012-12-31", 107.49),
    ("dow jones transportation average", "2013-12-31", 151.97),
    ("dow jones transportation average", "2014-12-31", 190.07),
    ("dow jones transportation average", "2015-12-31", 158.22),
    ("dow jones transportation average", "2016-12-31", 192.80),

    # FedEx (company – distractor)
    ("federal express corporation", "2011-12-31", 100.00),
    ("federal express corporation", "2012-12-31", 112.20),
    ("federal express corporation", "2013-12-31", 145.30),
    ("federal express corporation", "2014-12-31", 172.10),
    ("federal express corporation", "2015-12-31", 160.00),
    ("federal express corporation", "2016-12-31", 195.42),

    # Nasdaq Composite (index – distractor)
    ("nasdaq composite index", "2011-12-31", 100.00),
    ("nasdaq composite index", "2012-12-31", 117.45),
    ("nasdaq composite index", "2013-12-31", 165.12),
    ("nasdaq composite index", "2014-12-31", 187.03),
    ("nasdaq composite index", "2015-12-31", 189.20),
    ("nasdaq composite index", "2016-12-31", 209.88),
]

###########################################################################
# Database creation logic                                                 #
###########################################################################

def create_database(db_path: str) -> None:
    """Create an SQLite database with several inter-related tables.

    The schema purposefully splits what was a single table in the basic
    environment into multiple tables, thereby forcing multi-hop reasoning
    (e.g., resolving an alias → fetching entity_id → retrieving performance
    data).  Additional distractor rows/entities make the environment more
    challenging without altering the ground-truth answer.
    """

    # Ensure parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # Drop tables if they already exist (idempotency)
    cur.executescript(
        """
        DROP TABLE IF EXISTS aliases;
        DROP TABLE IF EXISTS performance_series;
        DROP TABLE IF EXISTS entities;
        """
    )

    # Create tables ------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE entities (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE,
            type   TEXT NOT NULL      -- e.g. 'company', 'index', 'etf', ...
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE aliases (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id  INTEGER NOT NULL,
            alias      TEXT NOT NULL UNIQUE,
            FOREIGN KEY (entity_id) REFERENCES entities(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE performance_series (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id    INTEGER NOT NULL,
            period_end   TEXT    NOT NULL,      -- ISO date yyyy-mm-dd
            cumulative_value REAL NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities(id)
        );
        """
    )

    # Insert entities ----------------------------------------------------
    for name, etype in ALL_ENTITIES:
        cur.execute(
            "INSERT INTO entities (name, type) VALUES (?, ?);",
            (name.lower(), etype.lower()),
        )

    # Resolve a helper map {canonical_name_lower -> entity_id}
    cur.execute("SELECT id, name FROM entities;")
    id_map = {row[1]: row[0] for row in cur.fetchall()}  # name_lower -> id

    # Insert aliases -----------------------------------------------------
    for canonical_name, alias in ALIASES:
        ent_id = id_map[canonical_name.lower()]
        cur.execute(
            "INSERT INTO aliases (entity_id, alias) VALUES (?, ?);",
            (ent_id, alias.lower()),
        )

    # By design, also insert each canonical name as its own alias (handy)
    for canonical_name, _ in ALL_ENTITIES:
        ent_id = id_map[canonical_name.lower()]
        cur.execute(
            "INSERT INTO aliases (entity_id, alias) VALUES (?, ?);",
            (ent_id, canonical_name.lower()),
        )

    # Insert performance-series data ------------------------------------
    for ent_name, dt, value in PERF_DATA:
        ent_id = id_map[ent_name.lower()]
        cur.execute(
            "INSERT INTO performance_series (entity_id, period_end, cumulative_value) VALUES (?, ?, ?);",
            (ent_id, dt, value),
        )

    con.commit()
    con.close()

###########################################################################
# CLI entry-point                                                        #
###########################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Augmented synthetic DB generator for financial-return data."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)
