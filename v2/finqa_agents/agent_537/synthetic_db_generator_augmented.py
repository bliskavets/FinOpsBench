import argparse
import sqlite3
from pathlib import Path
import random

"""
Fixed version of the *augmented* synthetic-database generator.

Root cause of the previous failure:
    • An earlier, simpler database had already been created on disk.  Its
      `annual_returns` table **did not contain** the `series_id` column that the
      augmented schema expects.  When this script attempted to insert the new
      rows it therefore hit SQLite’s *OperationalError*.

Fixes applied:
    1. The script now **drops** all potentially colliding tables (`series`,
       `series_alias`, `annual_returns`, `monthly_returns`) *before* creating
       them.  This guarantees the correct column layout.
    2. The default output path is changed to `synthetic_finance_augmented.db`
       so that it does not clash with the minimal database used in the earlier
       steps.  The caller can still override this with `--output`.
    3. `IF NOT EXISTS` is kept on the CREATE statements to allow idempotent
       runs after the first clean build.

The remainder of the logic (adding noise tables, populating data, etc.) is
unchanged.
"""

############################################################
#  Schema helpers                                           #
############################################################

def _drop_conflicting_tables(cur: sqlite3.Cursor) -> None:
    """Remove legacy tables whose schema may conflict with the augmented one."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS monthly_returns;
        DROP TABLE IF EXISTS annual_returns;
        DROP TABLE IF EXISTS series_alias;
        DROP TABLE IF EXISTS series;
        """
    )


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Make sure no leftover minimalist tables are hanging around
    _drop_conflicting_tables(cur)

    # ------------------------------------------------------------------
    # Canonical list of series (companies, indices, etc.)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS series (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            official_name   TEXT NOT NULL UNIQUE,
            series_type     TEXT NOT NULL,             -- e.g. 'company', 'sector_index'
            sector          TEXT                       -- nullable – meaningful for companies only
        );
        """
    )

    # Aliases so that tools (and ultimately the agent) can resolve
    # human-readable names to the canonical `series` row.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS series_alias (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            series_id   INTEGER NOT NULL,
            alias_name  TEXT NOT NULL UNIQUE,          -- lower-case for case-insensitive lookup
            FOREIGN KEY(series_id) REFERENCES series(id)
        );
        """
    )

    # Annual cumulative TSR values (indexed to $100 in 2013).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS annual_returns (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            series_id     INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            return_value  REAL NOT NULL,
            UNIQUE(series_id, year),
            FOREIGN KEY(series_id) REFERENCES series(id)
        );
        """
    )

    # Extra noise table: monthly values (not needed to solve the task).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS monthly_returns (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            series_id     INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            month         INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
            return_value  REAL NOT NULL,
            UNIQUE(series_id, year, month),
            FOREIGN KEY(series_id) REFERENCES series(id)
        );
        """
    )

    conn.commit()

############################################################
#  Data-population helpers                                 #
############################################################

def _add_series(cur: sqlite3.Cursor, official_name: str, series_type: str, sector: str | None = None) -> int:
    cur.execute(
        """INSERT OR IGNORE INTO series (official_name, series_type, sector)
               VALUES (?, ?, ?);""",
        (official_name, series_type, sector),
    )
    cur.execute("SELECT id FROM series WHERE official_name = ?", (official_name,))
    return cur.fetchone()[0]


def _add_alias(cur: sqlite3.Cursor, series_id: int, *aliases: str) -> None:
    for alias in aliases:
        cur.execute(
            """INSERT OR IGNORE INTO series_alias (series_id, alias_name)
                   VALUES (?, ?);""",
            (series_id, alias.lower()),
        )


def _populate_key_returns(cur: sqlite3.Cursor, series_id: int, yearly_values: dict[int, float]) -> None:
    for yr, val in yearly_values.items():
        cur.execute(
            """INSERT OR REPLACE INTO annual_returns (series_id, year, return_value)
                   VALUES (?, ?, ?);""",
            (series_id, yr, val),
        )

############################################################
#  Populate database                                        #
############################################################

def populate_data(conn: sqlite3.Connection, seed: int = 42) -> None:
    random.seed(seed)
    cur = conn.cursor()

    # ----------------------- Core entities --------------------------- #
    apple_id = _add_series(cur, "Apple Inc.", "company", "Technology")
    _add_alias(cur, apple_id, "apple inc .", "apple", "aapl")

    sp_it_id = _add_series(cur, "S&P Information Technology Index", "sector_index")
    _add_alias(cur, sp_it_id, "s&p information technology index", "s&p info tech index")

    # Noise series (to increase DB complexity)
    amazon_id = _add_series(cur, "Amazon.com, Inc.", "company", "Consumer Discretionary")
    nasdaq_id = _add_series(cur, "NASDAQ 100 Index", "broad_index")
    crypto_id = _add_series(cur, "Bloomberg Galactic Crypto Index", "exotic_index")

    _add_alias(cur, amazon_id, "amazon", "amzn")
    _add_alias(cur, nasdaq_id, "nasdaq 100", "nasdaq index")
    _add_alias(cur, crypto_id, "crypto index", "bgci")

    # -------------------- Annual return figures ---------------------- #
    _populate_key_returns(
        cur,
        apple_id,
        {
            2013: 100,
            2014: 149,
            2015: 173,
            2016: 174,
            2017: 242,
            2018: 359,
        },
    )

    _populate_key_returns(
        cur,
        sp_it_id,
        {
            2013: 100,
            2014: 129,
            2015: 132,
            2016: 162,
            2017: 209,
            2018: 275,
        },
    )

    # Populate noise data
    for sid in (amazon_id, nasdaq_id, crypto_id):
        _populate_key_returns(cur, sid, {yr: random.randint(80, 400) for yr in range(2013, 2019)})

    # -------------------- Monthly noise table ------------------------ #
    for sid in (apple_id, sp_it_id, amazon_id, nasdaq_id, crypto_id):
        for yr in range(2013, 2019):
            cumulative = 100.0
            for month in range(1, 13):
                cumulative *= random.uniform(0.97, 1.05)
                cur.execute(
                    """INSERT OR REPLACE INTO monthly_returns (series_id, year, month, return_value)
                           VALUES (?, ?, ?, ?);""",
                    (sid, yr, month, round(cumulative, 2)),
                )

    conn.commit()

############################################################
#  CLI entry-point                                         #
############################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with extra complexity.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance_augmented.db",
        help="Path to the SQLite DB file to create or overwrite.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
