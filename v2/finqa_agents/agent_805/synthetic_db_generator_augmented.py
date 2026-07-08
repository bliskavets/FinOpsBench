import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform, seed

"""
Augmented synthetic database generator (FIXED VERSION)
-----------------------------------------------------
The previous iteration failed because the helper `_id_by_name` attempted to
construct the primary-key column name via a naive string trick that produced
non-existent column names (e.g. *business_segment_id* instead of *segment_id*).
This version introduces an explicit mapping so that the correct column is
selected for every table.  No other behavioural changes were made.
"""

def create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        DROP TABLE IF EXISTS quarter_metrics;
        DROP TABLE IF EXISTS segment_metrics;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS business_segments;

        CREATE TABLE business_segments (
            segment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL,
            description    TEXT
        );

        CREATE TABLE fiscal_years (
            year_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year  INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            metric_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL,
            unit           TEXT DEFAULT 'millions'
        );

        CREATE TABLE segment_metrics (
            segment_id     INTEGER NOT NULL,
            year_id        INTEGER NOT NULL,
            metric_id      INTEGER NOT NULL,
            value          REAL NOT NULL,
            PRIMARY KEY (segment_id, year_id, metric_id),
            FOREIGN KEY (segment_id) REFERENCES business_segments(segment_id),
            FOREIGN KEY (year_id)    REFERENCES fiscal_years(year_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        );

        CREATE TABLE quarter_metrics (
            segment_id     INTEGER NOT NULL,
            year_id        INTEGER NOT NULL,
            quarter        INTEGER CHECK(quarter BETWEEN 1 AND 4),
            metric_id      INTEGER NOT NULL,
            value          REAL NOT NULL,
            PRIMARY KEY (segment_id, year_id, quarter, metric_id),
            FOREIGN KEY (segment_id) REFERENCES business_segments(segment_id),
            FOREIGN KEY (year_id)    REFERENCES fiscal_years(year_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        );
        """
    )


def populate_dimensions(cur: sqlite3.Cursor) -> None:
    segments = [
        ("Space Systems", "Satellites, deep-space exploration, launch services"),
        ("Aeronautics", "Military and commercial aircraft"),
        ("Missiles & Fire Control", "Missile defence systems"),
        ("Rotary & Mission Systems", "Helicopters, combat ships, sensors"),
    ]
    cur.executemany("INSERT INTO business_segments (name, description) VALUES (?, ?)", segments)

    years = list(range(2009, 2016))
    cur.executemany("INSERT INTO fiscal_years (calendar_year) VALUES (?)", [(y,) for y in years])

    metrics = [
        ("net_sales", "millions of USD"),
        ("operating_profit", "millions of USD"),
        ("backlog", "millions of USD"),
    ]
    cur.executemany("INSERT INTO metrics (name, unit) VALUES (?, ?)", metrics)


# ----------------------------------------------------------------------------
# Helper utilities
# ----------------------------------------------------------------------------

def _id_by_name(cur: sqlite3.Cursor, table: str, name_col: str, value: str) -> int:
    """Return the primary-key ID for *value* within *table*.*name_col*.

    The ID column name cannot always be deduced via a mechanical rule, so we
    rely on an explicit map.
    """
    id_col_map = {
        "business_segments": "segment_id",
        "metrics": "metric_id",
        "fiscal_years": "year_id",
    }
    id_col = id_col_map.get(table)
    if id_col is None:
        raise ValueError(f"Unknown table '{table}' for _id_by_name helper")

    cur.execute(f"SELECT {id_col} FROM {table} WHERE {name_col} = ?", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"{value!r} not found in {table}")
    return row[0]


def populate_fact_tables(cur: sqlite3.Cursor) -> None:
    seed(42)  # deterministic noise

    space_id = _id_by_name(cur, "business_segments", "name", "Space Systems")
    aero_id = _id_by_name(cur, "business_segments", "name", "Aeronautics")
    mfc_id = _id_by_name(cur, "business_segments", "name", "Missiles & Fire Control")

    net_sales_id = _id_by_name(cur, "metrics", "name", "net_sales")
    op_profit_id = _id_by_name(cur, "metrics", "name", "operating_profit")
    backlog_id = _id_by_name(cur, "metrics", "name", "backlog")

    # Calendar year ➜ surrogate key mapping
    cur.execute("SELECT year_id, calendar_year FROM fiscal_years")
    year_map = {cal: yid for yid, cal in cur.fetchall()}

    # ---- TRUE rows (needed for the correct answer) ----------------------
    true_rows = [
        (space_id, year_map[2011], net_sales_id, 8161),
        (space_id, year_map[2012], net_sales_id, 8347),
        (space_id, year_map[2013], net_sales_id, 7958),

        (space_id, year_map[2011], op_profit_id, 1063),
        (space_id, year_map[2012], op_profit_id, 1083),
        (space_id, year_map[2013], op_profit_id, 1045),

        (space_id, year_map[2011], backlog_id, 16000),
        (space_id, year_map[2012], backlog_id, 18100),
        (space_id, year_map[2013], backlog_id, 20500),
    ]

    # ---- Noisy synthetic data ------------------------------------------
    noisy_rows = []
    for seg_id in [aero_id, mfc_id, space_id]:
        for year in range(2009, 2016):
            if seg_id == space_id and year in (2011, 2012, 2013):
                continue  # true rows already inserted
            yid = year_map[year]

            base = randint(6000, 12000)
            ns = base + randint(-500, 500)
            op = int(0.13 * ns) + randint(-50, 50)
            bl = ns * randint(2, 4)

            noisy_rows.extend([
                (seg_id, yid, net_sales_id, ns),
                (seg_id, yid, op_profit_id, op),
                (seg_id, yid, backlog_id, bl),
            ])

    cur.executemany(
        """
        INSERT INTO segment_metrics (segment_id, year_id, metric_id, value)
        VALUES (?,?,?,?)
        """,
        true_rows + noisy_rows,
    )

    # ---- Quarterly noise (pure distraction) ----------------------------
    quarter_rows = []
    for seg_id in [space_id, aero_id, mfc_id]:
        for cal_year, yid in year_map.items():
            for q in range(1, 5):
                annual_val = _approximate_annual(cur, seg_id, yid, net_sales_id)
                q_val = annual_val / 4 * uniform(0.9, 1.1)
                quarter_rows.append((seg_id, yid, q, net_sales_id, round(q_val, 2)))
    cur.executemany(
        """
        INSERT INTO quarter_metrics (segment_id, year_id, quarter, metric_id, value)
        VALUES (?,?,?,?,?)
        """,
        quarter_rows,
    )


def _approximate_annual(cur: sqlite3.Cursor, seg_id: int, year_id: int, metric_id: int) -> float:
    cur.execute(
        """
        SELECT value FROM segment_metrics
        WHERE segment_id = ? AND year_id = ? AND metric_id = ?
        """,
        (seg_id, year_id, metric_id),
    )
    row = cur.fetchone()
    return float(row[0]) if row else float(randint(7000, 11000))


def create_database(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        create_schema(cur)
        populate_dimensions(cur)
        populate_fact_tables(cur)
        conn.commit()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented sqlite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()

    create_database(db_path)
    print(f"Augmented synthetic database successfully written to {db_path}")


if __name__ == "__main__":
    main()