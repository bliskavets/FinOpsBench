import argparse
import sqlite3
from pathlib import Path
from random import uniform, randint, seed

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds on the minimal schema created in the basic
version but introduces several additional tables, relationships and a larger
set of (mostly distracting) data.  The objective is to make the environment
harder for a reasoning-and-tool-using agent while *still* keeping the
information required to answer the operating-margin question fully
accessible.

Key design decisions for added complexity:

1. Star-schema style data model:  a dimension_year table plus multiple fact
   tables referencing it.  The relevant operating-margin numbers are now
   stored in a generic fact_financial_metric table together with many
   irrelevant metrics (noise).

2. A metric_catalog table enumerates all financial metrics and their textual
   names.  Only one of them – metric_code = 'OPMARGIN' – is needed for the
   task.

3. Several *decoy* years (2011 and 2015) are inserted.  They purposely carry a
   flag include_in_analysis = 0 so that well-designed tools can filter them
   out, whereas naïve agents may include them and obtain a wrong result.

4. Additional quarterly figures and qualitative scenario notes are inserted to
   clutter the database further.

The generator remains deterministic and idempotent: running it twice will
re-create the database from scratch with the same content (apart from the
random quarterly noise, which, however, is irrelevant to the correct plan).
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

###############################################################################
# Static data – the *core* information needed to answer the question.
###############################################################################

# (year, operating-margin in percent)
OPERATING_MARGINS = [
    (2012, 19.6),
    (2013, 19.8),
    (2014, 21.0),
]

# Years that *exist* in the DB but must NOT be considered for the calculation
DISTRACTOR_YEARS = [2011, 2015]

###############################################################################
# Helper utilities
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Dimension table for years (could hold more attributes later)
    cur.execute(
        """
        CREATE TABLE dimension_year (
            year                INTEGER PRIMARY KEY,
            description         TEXT,
            include_in_analysis INTEGER NOT NULL DEFAULT 1
        );
        """
    )

    # Catalog of metric codes
    cur.execute(
        """
        CREATE TABLE metric_catalog (
            metric_code  TEXT PRIMARY KEY,
            metric_name  TEXT NOT NULL,
            unit         TEXT
        );
        """
    )

    # Fact table for yearly financial metrics
    cur.execute(
        """
        CREATE TABLE fact_financial_metric (
            year         INTEGER,
            metric_code  TEXT,
            value        REAL,
            PRIMARY KEY (year, metric_code),
            FOREIGN KEY (year)        REFERENCES dimension_year(year),
            FOREIGN KEY (metric_code) REFERENCES metric_catalog(metric_code)
        );
        """
    )

    # An entirely superfluous fact table – quarterly numbers (noise)
    cur.execute(
        """
        CREATE TABLE quarterly_financial_metric (
            year         INTEGER,
            quarter      INTEGER,
            metric_code  TEXT,
            value        REAL,
            PRIMARY KEY (year, quarter, metric_code)
        );
        """
    )

    # A notes table, purely narrative noise
    cur.execute(
        """
        CREATE TABLE scenario_notes (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            note TEXT NOT NULL
        );
        """
    )

    conn.commit()


def populate_static_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1. Years – mark distractors with include_in_analysis = 0
    all_years = [y for y, _ in OPERATING_MARGINS] + DISTRACTOR_YEARS
    rows = [
        (year,
         f"Synthetic fiscal year {year}",
         0 if year in DISTRACTOR_YEARS else 1)
        for year in all_years
    ]
    cur.executemany(
        "INSERT INTO dimension_year(year, description, include_in_analysis) VALUES (?,?,?);",
        rows,
    )

    # 2. Metric catalog – only a handful of entries
    metric_catalog_rows = [
        ("OPMARGIN", "Operating Margin", "%"),
        ("REVENUE", "Total Revenue", "USDm"),
        ("OPINCOME", "Operating Income", "USDm"),
    ]
    cur.executemany(
        "INSERT INTO metric_catalog(metric_code, metric_name, unit) VALUES (?,?,?);",
        metric_catalog_rows,
    )

    # 3. Fact – operating margins (the *important* numbers)
    op_rows = [(year, "OPMARGIN", val) for year, val in OPERATING_MARGINS]
    cur.executemany(
        "INSERT INTO fact_financial_metric(year, metric_code, value) VALUES (?,?,?);",
        op_rows,
    )

    # 4. Fact – revenue & operating income (noise but realistic)
    rev_rows = [
        (2012, "REVENUE", 7632),
        (2013, "REVENUE", 7789),
        (2014, "REVENUE", 7834),
    ]
    opincome_rows = [
        (2012, "OPINCOME", 1493),
        (2013, "OPINCOME", 1540),
        (2014, "OPINCOME", 1648),
    ]
    cur.executemany("INSERT INTO fact_financial_metric(year, metric_code, value) VALUES (?,?,?);", rev_rows + opincome_rows)

    # 5. Quarterly noise – random numbers, not used anywhere else
    seed(42)
    q_rows = []
    for yr in all_years:
        for q in (1, 2, 3, 4):
            # Random quarterly operating margin fluctuating around yearly value (or 20 if unknown)
            base = next((v for y, v in OPERATING_MARGINS if y == yr), 20.0)
            q_val = round(base + uniform(-1.0, 1.0), 2)
            q_rows.append((yr, q, "OPMARGIN", q_val))
    cur.executemany(
        "INSERT INTO quarterly_financial_metric(year, quarter, metric_code, value) VALUES (?,?,?,?);",
        q_rows,
    )

    # 6. Scenario notes – textual noise
    cur.execute("INSERT INTO scenario_notes(note) VALUES (?)", (
        "In 2014 the global insurance market remained soft with flat pricing.",
    ))

    conn.commit()

###############################################################################
# Entry point
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure a clean slate for idempotency

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_static_data(conn)

    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
