import argparse
import sqlite3
from pathlib import Path
from random import uniform

"""
Augmented Synthetic DB Generator (fixed version)
------------------------------------------------
This script creates **richer** tables on top of the *minimal* synthetic_finance.db
schema produced earlier.  The original DB already contains:
    segments(id, name)
    goodwill_balances(id, year, segment_id, amount)

The buggy version attempted to redefine `segments` with new columns (`code`,
`full_name`), which failed if the DB already existed.  The revised version
keeps the original `segments` layout (only `name`) and stores extra metadata
in separate tables.
"""

###############################################################################
# Helper functions
###############################################################################

def _create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ----------------------------------------------------------------------
    # 1) segments ( **original** layout ) – id, name
    # ----------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments(
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # ----------------------------------------------------------------------
    # 2) segment_aliases  (many-to-one → segments)
    # ----------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_aliases(
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            alias       TEXT UNIQUE NOT NULL,
            segment_id  INTEGER     NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )

    # ----------------------------------------------------------------------
    # 3) balance_types & balances (goodwill is only one type)
    # ----------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS balance_types(
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS balances(
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id      INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            balance_type_id INTEGER NOT NULL,
            amount          REAL    NOT NULL,
            unit            TEXT    NOT NULL DEFAULT 'millions',
            FOREIGN KEY(segment_id)      REFERENCES segments(id),
            FOREIGN KEY(balance_type_id) REFERENCES balance_types(id)
        );
        """
    )

    # ----------------------------------------------------------------------
    # 4) Additional distraction table (exchange_rates) – **not needed**
    # ----------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS exchange_rates(
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            currency    TEXT    NOT NULL,
            rate_to_usd REAL    NOT NULL
        );
        """
    )

    conn.commit()


def _seed_reference_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) Segments (insert only if missing)
    # ------------------------------------------------------------------
    segments = ["IAN", "CMG", "XYZ"]  # XYZ is intentional noise
    cur.executemany("INSERT OR IGNORE INTO segments(name) VALUES (?)",
                    [(s,) for s in segments])

    # Fetch mapping segment_name -> id
    cur.execute("SELECT id, name FROM segments")
    seg_map = {name: seg_id for seg_id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2) Segment aliases (extra indirection)
    # ------------------------------------------------------------------
    aliases = [
        ("Integrated Agency", seg_map["IAN"]),
        ("IAN",               seg_map["IAN"]),  # self-alias
        ("Constituency MG",   seg_map["CMG"]),
        ("CMG",               seg_map["CMG"]),
        ("Experimental",      seg_map["XYZ"]),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO segment_aliases(alias, segment_id) VALUES (?,?)",
        aliases,
    )

    # ------------------------------------------------------------------
    # 3) Balance types
    # ------------------------------------------------------------------
    balance_types = ["goodwill", "total_assets", "cash", "intangibles"]
    cur.executemany("INSERT OR IGNORE INTO balance_types(name) VALUES (?)",
                    [(bt,) for bt in balance_types])
    cur.execute("SELECT id, name FROM balance_types")
    bt_map = {name: bt_id for bt_id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 4) Balances – core goodwill data **plus** plenty of noise
    # ------------------------------------------------------------------
    balances_to_insert = []

    # — True goodwill figures (unit = millions)
    goodwill_data = [
        ("IAN", 2007, 2789.7),
        ("CMG", 2007, 441.9),
        ("IAN", 2008, 2790.0),
        ("CMG", 2008, 430.9),
        ("IAN", 2009, 2885.6),
        ("CMG", 2009, 435.4),
    ]
    for seg_name, yr, amt in goodwill_data:
        balances_to_insert.append(
            (seg_map[seg_name], yr, bt_map["goodwill"], amt, "millions")
        )

    # — Inject misleading / irrelevant rows
    for year in range(2006, 2011):
        #      Noise goodwill for XYZ
        balances_to_insert.append(
            (seg_map["XYZ"], year, bt_map["goodwill"], uniform(100.0, 300.0), "millions")
        )
        #      Cash balances for all segments (stored in THOUSANDS)
        for seg_name in seg_map:
            balances_to_insert.append(
                (seg_map[seg_name], year, bt_map["cash"], uniform(50_000.0, 150_000.0), "thousands")
            )

    cur.executemany(
        """
        INSERT INTO balances(segment_id, year, balance_type_id, amount, unit)
        VALUES (?,?,?,?,?)
        """,
        balances_to_insert,
    )

    # ------------------------------------------------------------------
    # 5) Exchange rates (decoy)
    # ------------------------------------------------------------------
    for year in range(2006, 2011):
        for ccy in ["EUR", "GBP", "JPY"]:
            cur.execute(
                "INSERT INTO exchange_rates(year, currency, rate_to_usd) VALUES (?,?,?)",
                (year, ccy, round(uniform(0.5, 1.5), 4)),
            )

    conn.commit()

###############################################################################
# Main entry point
###############################################################################

def main() -> None:  # noqa: D401
    """Build / augment the synthetic finance SQLite DB."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path for the SQLite database (will be created or updated)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        _create_tables(conn)
        _seed_reference_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
