import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic DB generator (FIXED)
---------------------------------------
The previous version failed because it attempted to insert rows into the
`metrics` table without providing a `group_name`, even though the column is
`NOT NULL`.  This version introduces a dedicated helper `get_metric_id()` that
always supplies an appropriate *group_name* at insertion time.  The remainder
of the design (additional noise, richer schema, etc.) is unchanged.
"""

# ---------------------------------------------------------------------------
# Hard-coded figures for the Investing & Lending segment (in millions USD)
# ---------------------------------------------------------------------------
IL_EQUITY_SPLIT = {
    2018: {
        "equity securities  corporate": 2700,
        "equity securities  real estate": 1755,   # total 4,455
        "equity securities  trading": 0,          # noise
    },
    2017: {
        "equity securities  corporate": 3000,
        "equity securities  real estate": 1578,   # total 4,578
        "equity securities  trading": 0,
    },
    2016: {
        "equity securities  corporate": 1500,
        "equity securities  real estate": 1073,   # total 2,573
        "equity securities  trading": 0,
    },
}

# Some irrelevant data to add distraction
OTHER_SEGMENTS = [
    ("global markets", {
        2018: {"equity securities  corporate": 123, "equity securities  real estate": 45},
        2017: {"equity securities  corporate": 99,  "equity securities  real estate": 54},
        2016: {"equity securities  corporate": 110, "equity securities  real estate": 30},
    }),
    ("asset management", {
        2018: {"equity securities  corporate": 210, "equity securities  real estate": 180},
        2017: {"equity securities  corporate": 190, "equity securities  real estate": 160},
        2016: {"equity securities  corporate": 175, "equity securities  real estate": 140},
    }),
]

ADDITIONAL_METRICS = [
    "debt securities and loans",
    "operating expenses",
    "provision for credit losses",
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def ensure_dir(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)


def get_id(conn: sqlite3.Connection, table: str, key_col: str, key_val):
    """Return the `id` from *table* where *key_col* = *key_val* (insert if missing)."""
    cur = conn.execute(f"SELECT id FROM {table} WHERE {key_col}=?", (key_val,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur = conn.execute(f"INSERT INTO {table}({key_col}) VALUES(?)", (key_val,))
    return cur.lastrowid


def get_metric_group(name: str) -> str:
    """Derive *group_name* from a full metric *name*."""
    if name.startswith("equity securities"):
        return "equity securities"
    return name  # default: its own group


def get_metric_id(conn: sqlite3.Connection, metric_name: str):
    """Like *get_id* but specialised for the *metrics* table with group_name."""
    cur = conn.execute("SELECT id FROM metrics WHERE name=?", (metric_name,))
    row = cur.fetchone()
    if row:
        return row[0]

    group_name = get_metric_group(metric_name)
    cur = conn.execute(
        "INSERT INTO metrics(name, group_name) VALUES(?, ?)",
        (metric_name, group_name),
    )
    return cur.lastrowid


# ---------------------------------------------------------------------------
# Build DB
# ---------------------------------------------------------------------------

def build_db(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")

    # -------------------------------------------------------------------
    # Schema creation
    # -------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS segments(
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics(
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            group_name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS calendar_years(
            id INTEGER PRIMARY KEY,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS earnings(
            id INTEGER PRIMARY KEY,
            segment_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            amount     INTEGER NOT NULL,
            unit       TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY(segment_id)  REFERENCES segments(id),
            FOREIGN KEY(metric_id)   REFERENCES metrics(id),
            FOREIGN KEY(year_id)     REFERENCES calendar_years(id)
        );
        """
    )

    # -------------------------------------------------------------------
    # Populate reference tables
    # -------------------------------------------------------------------
    years_to_insert = {2016, 2017, 2018, 2019}
    for yr in years_to_insert:
        get_id(conn, "calendar_years", "year", yr)

    # Insert metrics (both equity sub-metrics and additional ones)
    equity_submetrics = [
        "equity securities  corporate",
        "equity securities  real estate",
        "equity securities  trading",   # always zero for IL, acts as noise
    ]
    for m in equity_submetrics:
        get_metric_id(conn, m)
    for m in ADDITIONAL_METRICS:
        get_metric_id(conn, m)

    # -------------------------------------------------------------------
    # Insert earnings rows
    # -------------------------------------------------------------------
    def add_row(seg: str, yr: int, metric: str, amount: int):
        segment_id = get_id(conn, "segments", "name", seg)
        metric_id = get_metric_id(conn, metric)
        year_id = get_id(conn, "calendar_years", "year", yr)
        conn.execute(
            "INSERT INTO earnings(segment_id, metric_id, year_id, amount) VALUES(?,?,?,?)",
            (segment_id, metric_id, year_id, amount),
        )

    # Investing & Lending (relevant segment)
    seg_name = "investing & lending"
    for yr, metric_map in IL_EQUITY_SPLIT.items():
        for metric_name, amount in metric_map.items():
            add_row(seg_name, yr, metric_name, amount)

    # Distractor segment data
    for seg, data in OTHER_SEGMENTS:
        for yr, mp in data.items():
            for metric_name, amount in mp.items():
                add_row(seg, yr, metric_name, amount)

    # Additional unrelated metrics for all segments/years (noise)
    for seg in [seg_name] + [s for s, _ in OTHER_SEGMENTS]:
        for yr in years_to_insert:
            for metric in ADDITIONAL_METRICS:
                noise_val = (hash((seg, yr, metric)) % 900) + 100
                add_row(seg, yr, metric, noise_val)

    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Augmented synthetic finance DB generator (fixed)")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB output path")
    args = parser.parse_args()

    output_path = Path(args.output)
    ensure_dir(output_path)

    with sqlite3.connect(output_path) as conn:
        build_db(conn)


if __name__ == "__main__":
    main()
