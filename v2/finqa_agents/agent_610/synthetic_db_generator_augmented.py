import argparse
import random
import sqlite3
from datetime import datetime, timedelta

###############################################################################
#  Augmented synthetic database generator                                      #
#  -------------------------------------------------------------------------  #
#  The previous version crashed because a *minimal* database (created in a     #
#  prior step) was already present on disk. That database defined              #
#  ``cumulative_returns`` **without** the ``entity_id`` foreign-key column.    #
#                                                                              #
#  When we attempted to INSERT rows that referenced ``entity_id`` the run      #
#  failed with:                                                                #
#      sqlite3.OperationalError: table cumulative_returns has no column named  #
#      entity_id                                                               #
#                                                                              #
#  To make the script idempotent – and immune to any legacy schema – we now    #
#  *always* drop the relevant tables before recreating them with the richer    #
#  schema used by the augmented environment.                                   #
###############################################################################

def recreate_schema(conn: sqlite3.Connection) -> None:
    """(Re)create the complete augmented schema from scratch.

    Any existing tables that collide with the augmented schema are dropped
    first so that we never run into column-mismatch problems when the script
    is executed multiple times on the same SQLite file.
    """

    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Purge previous versions of the tables that we are about to create.
    # ---------------------------------------------------------------------
    tables_to_drop = [
        "daily_prices",
        "cumulative_returns",
        "entity_sector",
        "entities",
        "sectors",
    ]
    for tbl in tables_to_drop:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    # ---------------------------------------------------------------------
    # 2. Core reference data
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE entities (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            type    TEXT NOT NULL              -- 'stock' | 'index'
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE sectors (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE entity_sector (
            entity_id INTEGER NOT NULL,
            sector_id INTEGER NOT NULL,
            PRIMARY KEY (entity_id, sector_id),
            FOREIGN KEY (entity_id) REFERENCES entities(id),
            FOREIGN KEY (sector_id)  REFERENCES sectors(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # 3. Table required for answering the *actual* question
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id    INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            return_value REAL    NOT NULL,
            UNIQUE(entity_id, year),
            FOREIGN KEY (entity_id) REFERENCES entities(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # 4. A completely irrelevant but realistic-looking table (decoy)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE daily_prices (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id   INTEGER NOT NULL,
            date        TEXT NOT NULL,            -- ISO date YYYY-MM-DD
            close_price REAL NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities(id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_entities_and_sectors(cur: sqlite3.Cursor):
    # 1️⃣  Insert sectors ---------------------------------------------------
    sectors = ["Financials", "Technology", "Energy"]
    for sec in sectors:
        cur.execute("INSERT OR IGNORE INTO sectors (name) VALUES (?);", (sec,))

    # 2️⃣  Entities of interest plus a few decoys ---------------------------
    entities = [
        ("jpmorgan chase", "stock", "Financials"),
        ("s&p 500 index", "index", "Financials"),
        ("kbw bank index", "index", "Financials"),
        ("s&p financial index", "index", "Financials"),
        ("wells fargo", "stock", "Financials"),
        ("bank of america", "stock", "Financials"),
        ("nasdaq composite index", "index", "Technology"),
    ]

    for name, etype, sector in entities:
        # entity
        cur.execute(
            "INSERT OR IGNORE INTO entities (name, type) VALUES (?, ?);",
            (name, etype),
        )
        # link to sector
        cur.execute("SELECT id FROM entities WHERE name = ?;", (name,))
        entity_id = cur.fetchone()[0]
        cur.execute("SELECT id FROM sectors WHERE name = ?;", (sector,))
        sector_id = cur.fetchone()[0]
        cur.execute(
            "INSERT OR IGNORE INTO entity_sector (entity_id, sector_id) VALUES (?, ?);",
            (entity_id, sector_id),
        )


def insert_cumulative_returns(cur: sqlite3.Cursor):
    """Populate *all* cumulative-return series (truth + distractors)."""

    # Ground-truth series ---------------------------------------------------
    jpm_series = {
        2012: 100.00,
        2013: 136.71,
        2014: 150.22,
        2015: 162.79,
        2016: 219.06,
        2017: 277.62,
    }
    sp500_series = {
        2012: 100.00,
        2013: 132.37,
        2014: 150.48,
        2015: 152.55,
        2016: 170.78,
        2017: 208.05,
    }

    # Decoy series ---------------------------------------------------------
    def _make_decoy(base_series: dict[int, float], low: float, high: float):
        return {year: round(val * random.uniform(low, high), 2) for year, val in base_series.items()}

    decoy_series_map = {
        "kbw bank index": _make_decoy(sp500_series, 0.9, 1.3),
        "s&p financial index": _make_decoy(sp500_series, 0.9, 1.3),
        "wells fargo": _make_decoy(sp500_series, 0.8, 1.4),
        "bank of america": _make_decoy(sp500_series, 0.8, 1.4),
        "nasdaq composite index": _make_decoy(sp500_series, 1.0, 1.5),
    }

    # Helper ---------------------------------------------------------------
    def _insert_series(entity_name: str, series: dict[int, float]):
        cur.execute("SELECT id FROM entities WHERE name = ?;", (entity_name,))
        entity_id = cur.fetchone()[0]
        for year, value in series.items():
            cur.execute(
                """
                INSERT OR IGNORE INTO cumulative_returns (entity_id, year, return_value)
                VALUES (?, ?, ?);
                """,
                (entity_id, year, value),
            )

    _insert_series("jpmorgan chase", jpm_series)
    _insert_series("s&p 500 index", sp500_series)
    for ename, series in decoy_series_map.items():
        _insert_series(ename, series)


def random_walk_price(start_price: float, days: int = 365):
    price = start_price
    for _ in range(days):
        price *= random.uniform(0.995, 1.005)
        yield round(price, 2)


def insert_fake_daily_prices(cur: sqlite3.Cursor):
    """Generate 1-year of dummy daily prices for a single *decoy* entity."""

    cur.execute("SELECT id FROM entities WHERE name = 'wells fargo';")
    wells_id = cur.fetchone()[0]

    start_date = datetime(2017, 1, 1)
    for offset, p in enumerate(random_walk_price(55.0, 365)):
        day = start_date + timedelta(days=offset)
        cur.execute(
            "INSERT OR IGNORE INTO daily_prices (entity_id, date, close_price) VALUES (?, ?, ?);",
            (wells_id, day.strftime("%Y-%m-%d"), p),
        )


###############################################################################
# Main entry-point                                                            #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Create an *augmented* synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create or overwrite.",
    )
    args = parser.parse_args()

    # Open connection *before* deleting – SQLite will create the file if missing.
    conn = sqlite3.connect(args.output)

    # (Re)build schema from a clean slate
    recreate_schema(conn)

    cur = conn.cursor()
    insert_entities_and_sectors(cur)
    insert_cumulative_returns(cur)
    insert_fake_daily_prices(cur)

    conn.commit()
    conn.close()

    print(f"Augmented synthetic DB ready at '{args.output}'.")


if __name__ == "__main__":
    main()
