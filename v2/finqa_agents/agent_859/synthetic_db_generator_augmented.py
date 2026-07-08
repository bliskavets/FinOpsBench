import argparse
import sqlite3
from pathlib import Path
from random import randint, seed

"""
synthetic_db_generator_augmented.py
-----------------------------------
An *augmented* version of the synthetic-database generator that builds a
larger, more realistic schema around the containerboard-sales example.

Schema (star-shaped dimensional model)
=====================================
1. years
   | year_id INTEGER PK | fiscal_year INTEGER UNIQUE |

2. customer_segments
   | segment_id INTEGER PK | segment_name TEXT UNIQUE | description TEXT |

3. containerboard_sales
   | year_id INTEGER  (FK -> years)
   | segment_id INTEGER (FK -> customer_segments)
   | volume_tons INTEGER
   | PRIMARY KEY (year_id, segment_id)

4. *Distractor* tables that are **not** necessary to answer the question but
   add noise so that an agent must pick the right path:
   • financial_metrics(year_id INTEGER, metric_name TEXT, metric_value REAL)
   • production_facilities(facility_id INTEGER PK, name TEXT, country TEXT)
   • facility_output(year_id INTEGER, facility_id INTEGER, tons INTEGER)

Only the rows in `containerboard_sales` for the segment
"external domestic and export customers" and the fiscal years 2002/2003 are
actually relevant; everything else is filler.
"""

# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _exec(cursor, sql: str, params: tuple | None = None):
    cursor.execute(sql, params or ())


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def generate_augmented_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Core dimension tables ------------------------------------------------
    _exec(cur, """CREATE TABLE IF NOT EXISTS years (
                year_id     INTEGER PRIMARY KEY,
                fiscal_year INTEGER UNIQUE NOT NULL
            );""")

    _exec(cur, """CREATE TABLE IF NOT EXISTS customer_segments (
                segment_id   INTEGER PRIMARY KEY,
                segment_name TEXT UNIQUE NOT NULL,
                description  TEXT
            );""")

    # 2. Fact table with the data we require ----------------------------------
    _exec(cur, """CREATE TABLE IF NOT EXISTS containerboard_sales (
                year_id   INTEGER NOT NULL,
                segment_id INTEGER NOT NULL,
                volume_tons INTEGER NOT NULL,
                PRIMARY KEY (year_id, segment_id),
                FOREIGN KEY (year_id) REFERENCES years(year_id),
                FOREIGN KEY (segment_id) REFERENCES customer_segments(segment_id)
            );""")

    # 3. Distractor tables -----------------------------------------------------
    _exec(cur, """CREATE TABLE IF NOT EXISTS financial_metrics (
                year_id INTEGER,
                metric_name TEXT,
                metric_value REAL
            );""")

    _exec(cur, """CREATE TABLE IF NOT EXISTS production_facilities (
                facility_id INTEGER PRIMARY KEY,
                name TEXT,
                country TEXT
            );""")

    _exec(cur, """CREATE TABLE IF NOT EXISTS facility_output (
                year_id INTEGER,
                facility_id INTEGER,
                tons INTEGER
            );""")

    # -------------------------------------------------------------------
    # Populate dimension tables
    # -------------------------------------------------------------------
    years = list(range(2000, 2006))  # 2000 … 2005
    cur.executemany("INSERT OR IGNORE INTO years(fiscal_year) VALUES (?);",
                    [(y,) for y in years])

    segments = [
        ("external domestic and export customers", "All containerboard sold to third-party domestic/export clients"),
        ("internal consumption", "Containerboard consumed internally by converting operations"),
        ("specialty products", "Niche or special-order products")
    ]
    cur.executemany("INSERT OR IGNORE INTO customer_segments(segment_name, description) VALUES (?, ?);",
                    segments)

    # Map fiscal_year/segment_name to IDs for easy row insertion -------------
    cur.execute("SELECT year_id, fiscal_year FROM years;")
    year_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT segment_id, segment_name FROM customer_segments;")
    seg_map = {row[1]: row[0] for row in cur.fetchall()}

    # -------------------------------------------------------------------
    # Populate **relevant** rows in fact table (the answer depends on these)
    # -------------------------------------------------------------------
    relevant = [
        (year_map[2002], seg_map["external domestic and export customers"], 477_000),
        (year_map[2003], seg_map["external domestic and export customers"], 445_000),
    ]
    cur.executemany("""
        INSERT OR REPLACE INTO containerboard_sales(year_id, segment_id, volume_tons)
        VALUES (?, ?, ?);""", relevant)

    # -------------------------------------------------------------------
    # Populate **irrelevant / noise** rows
    # -------------------------------------------------------------------
    seed(42)
    noise_rows: list[tuple[int, int, int]] = []
    for y in years:
        for seg in ("internal consumption", "specialty products"):
            noise_rows.append((year_map[y], seg_map[seg], randint(350_000, 600_000)))
    cur.executemany("INSERT OR REPLACE INTO containerboard_sales(year_id, segment_id, volume_tons) VALUES (?, ?, ?);",
                    noise_rows)

    # Financial metrics & production facility noise --------------------------
    cur.executemany("INSERT OR IGNORE INTO production_facilities(name, country) VALUES (?, ?);",
                    [(f"Mill-{i}", country) for i, country in enumerate(["USA", "CAN", "MEX", "USA"], start=1)])

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with extra noise.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination SQLite file path. Default: synthetic_finance.db")
    args = parser.parse_args()

    generate_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
