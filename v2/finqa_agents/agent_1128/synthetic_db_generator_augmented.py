import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------

Creates a richer / more normalized SQLite database than the one used in the
basic environment.  The schema is deliberately over-engineered so that a solver
must issue several queries (or use several helper-tools) to reconstruct a
single KPI such as "operating profit for Space Systems in 2005".

Schema (ER-style overview)
==========================
segments
    id          INTEGER  PK
    name        TEXT     UNIQUE NOT NULL

segment_aliases        # allows referring to a segment by multiple labels
    id          INTEGER  PK
    segment_id  INTEGER  FK -> segments(id)
    alias       TEXT

metrics                  # one row per metric type (net_sales, op_profit, ...)
    id          INTEGER  PK
    code        TEXT     UNIQUE NOT NULL   e.g. "OP" for operating_profit
    name        TEXT                       human-readable name
    unit        TEXT                       description of units ("USD millions")

metric_values            # fully normalised fact table (segment, year, metric)
    id          INTEGER  PK
    segment_id  INTEGER  FK -> segments(id)
    year        INTEGER  NOT NULL
    metric_id   INTEGER  FK -> metrics(id)
    value       REAL

Additional noise tables (never used by the canonical solution) are also
created so that an LLM cannot just look at the schema and immediately pick the
relevant tables.
"""

# --------------------------------------------------------------------------------------
# Deterministic core data coming from the problem statement
# --------------------------------------------------------------------------------------
SPACE_SYSTEMS_CORE = {
    2006: {"net_sales": 7923, "operating_profit": 746, "backlog": 18768},
    2005: {"net_sales": 6820, "operating_profit": 609, "backlog": 15925},
    2004: {"net_sales": 6359, "operating_profit": 489, "backlog": 16112},
}

SEGMENTS = [
    "Space Systems",
    "Aeronautics",
    "Missiles & Fire Control",
    "Rotary & Mission Systems",
]

METRICS = [
    ("NS", "net_sales", "USD millions"),
    ("OP", "operating_profit", "USD millions"),
    ("BK", "backlog", "USD millions"),
    ("RD", "research_expense", "USD millions"),
    ("EMP", "employee_count", "people"),
]

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------

def _randint(rnd: random.Random, lower: int, upper: int) -> int:
    """Random helper with inclusive bounds (like SQL BETWEEN)."""
    return rnd.randint(lower, upper)


def build_db(output_path: str) -> None:
    # Ensure parent directories exist
    Path(output_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS segments (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS segment_aliases (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id  INTEGER NOT NULL REFERENCES segments(id),
            alias       TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            code  TEXT UNIQUE NOT NULL,
            name  TEXT NOT NULL,
            unit  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metric_values (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL REFERENCES segments(id),
            year       INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL REFERENCES metrics(id),
            value      REAL
        );

        -- A pure noise table
        CREATE TABLE IF NOT EXISTS quarterly_forecasts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id  INTEGER,
            fiscal_qtr  TEXT,
            forecast_ns REAL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate reference tables (segments, metrics)
    # ------------------------------------------------------------------
    for seg in SEGMENTS:
        cur.execute("INSERT OR IGNORE INTO segments(name) VALUES (?)", (seg,))

    for code, name, unit in METRICS:
        cur.execute(
            "INSERT OR IGNORE INTO metrics(code, name, unit) VALUES (?,?,?)",
            (code, name, unit),
        )

    # Add a couple of aliases for fun
    space_id = cur.execute("SELECT id FROM segments WHERE name='Space Systems'").fetchone()[0]
    cur.execute("INSERT OR IGNORE INTO segment_aliases(segment_id, alias) VALUES (?,?)", (space_id, "Space"))
    cur.execute("INSERT OR IGNORE INTO segment_aliases(segment_id, alias) VALUES (?,?)", (space_id, "Space-Sys"))

    # ------------------------------------------------------------------
    # Populate metric_values – deterministic rows for Space Systems first
    # ------------------------------------------------------------------
    metric_id_by_name = {
        row[1]: row[0] for row in cur.execute("SELECT id, name FROM metrics").fetchall()
    }

    def insert_metric(seg_name: str, year: int, metric_name: str, value: float):
        seg_id = cur.execute("SELECT id FROM segments WHERE name = ?", (seg_name,)).fetchone()[0]
        metric_id = metric_id_by_name[metric_name]
        cur.execute(
            "INSERT INTO metric_values(segment_id, year, metric_id, value) VALUES (?,?,?,?)",
            (seg_id, year, metric_id, value),
        )

    for yr, metrics in SPACE_SYSTEMS_CORE.items():
        for mname, val in metrics.items():
            insert_metric("Space Systems", yr, mname, val)

    # ------------------------------------------------------------------
    # Insert random but reproducible noise for other segments & years 2003-2008
    # ------------------------------------------------------------------
    for seg in SEGMENTS:
        for yr in range(2003, 2009):
            rnd = random.Random()
            rnd.seed(hash((seg, yr)) & 0xFFFFFFFF)
            for code, mname, _ in METRICS:
                # Skip the deterministic rows we have already inserted for Space Systems 2004-2006
                if seg == "Space Systems" and yr in SPACE_SYSTEMS_CORE and mname in SPACE_SYSTEMS_CORE[yr]:
                    continue
                # Invent some plausible ranges
                if mname == "net_sales":
                    value = _randint(rnd, 4000, 10000)
                elif mname == "operating_profit":
                    value = _randint(rnd, 300, 1000)
                elif mname == "backlog":
                    value = _randint(rnd, 12000, 26000)
                elif mname == "research_expense":
                    value = _randint(rnd, 100, 500)
                elif mname == "employee_count":
                    value = _randint(rnd, 5000, 25000)
                else:
                    value = None
                insert_metric(seg, yr, mname, value)

    # ------------------------------------------------------------------
    # Populate the noise table `quarterly_forecasts` just for extra clutter
    # ------------------------------------------------------------------
    fiscal_qtrs = ["Q1", "Q2", "Q3", "Q4"]
    for seg in SEGMENTS:
        seg_id = cur.execute("SELECT id FROM segments WHERE name=?", (seg,)).fetchone()[0]
        for yr in range(2005, 2008):
            for q in fiscal_qtrs:
                rnd = random.Random(hash((seg, yr, q)) & 0xFFFFFFFF)
                forecast = _randint(rnd, 1000, 3000)
                cur.execute(
                    "INSERT INTO quarterly_forecasts(segment_id, fiscal_qtr, forecast_ns) VALUES (?,?,?)",
                    (seg_id, f"{yr}-{q}", forecast),
                )

    # Finalise
    conn.commit()
    conn.close()


# --------------------------------------------------------------------------------------
# CLI entry point
# --------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Create augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    build_db(args.output)


if __name__ == "__main__":
    main()
