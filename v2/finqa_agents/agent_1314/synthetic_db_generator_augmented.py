import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* SQLite database than the minimal version
created in step-2.  The goal is to introduce additional indirections and
potential distractions so that an autonomous agent must reason over a
slightly more complex schema (e.g., joining across several tables) to
retrieve the two numeric values needed for the final calculation.

Schema overview (only the tables relevant to the eventual tools are
shown – you are free to add even more tables when experimenting):

1. disclosure_documents
   • document_id   – INTEGER PK
   • fiscal_year   – INTEGER (e.g. 2009)
   • doc_type      – TEXT   (e.g. "10-K", "10-Q")

2. inventory_notes
   • note_id       – INTEGER PK
   • document_id   – INTEGER FK → disclosure_documents.document_id
   • note_section  – TEXT (free-form; e.g. "inventory_costs")

3. inventory_metrics
   • metric_id     – INTEGER PK
   • note_id       – INTEGER FK → inventory_notes.note_id
   • metric_name   – TEXT (e.g. "excess_current_over_lifo")
   • amount        – REAL  (value stored **in millions of USD**)
   • unit          – TEXT  (always "million_usd" for our purposes)

A handful of irrelevant (distractor) rows / tables are added so that
hard-coded SELECTs that do not honour the metric_name or year will very
likely fail.
"""

# ---------------------------------------------------------------------------
#                              SCHEMA DEFINITION
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS disclosure_documents (
    document_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    fiscal_year   INTEGER NOT NULL,
    doc_type      TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS inventory_notes (
    note_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id   INTEGER NOT NULL,
    note_section  TEXT    NOT NULL,
    FOREIGN KEY (document_id)
        REFERENCES disclosure_documents(document_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS inventory_metrics (
    metric_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id       INTEGER NOT NULL,
    metric_name   TEXT    NOT NULL,
    amount        REAL    NOT NULL,
    unit          TEXT    NOT NULL,
    FOREIGN KEY (note_id)
        REFERENCES inventory_notes(note_id)
        ON DELETE CASCADE
);

-- A purely distractor table – never used by the golden path.
CREATE TABLE IF NOT EXISTS commodity_cost_estimates (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    fiscal_year   INTEGER,
    commodity     TEXT,
    estimated_increase_pct REAL
);
"""

# ---------------------------------------------------------------------------
#                             RAW DATA TO INSERT
# ---------------------------------------------------------------------------

# disclosure_documents rows: one per fiscal year (2006-2010) – some are 10-K, others 10-Q
DOCUMENT_ROWS: List[Tuple[int, int, str]] = [
    # (document_id, fiscal_year, doc_type)
    (1, 2006, "10-K"),
    (2, 2007, "10-K"),
    (3, 2008, "10-K"),
    (4, 2009, "10-K"),
    (5, 2010, "10-Q")  # distractor year / type
]

# inventory_notes rows: one per document that includes inventory disclosure
NOTE_ROWS: List[Tuple[int, int, str]] = [
    # (note_id, document_id, note_section)
    (10, 1, "inventory_costs"),
    (11, 2, "inventory_costs"),
    (12, 3, "inventory_costs"),
    (13, 4, "inventory_costs"),
    (14, 5, "inventory_costs")  # 2010 – not actually used
]

# inventory_metrics rows.  Important rows are those where metric_name ==
# "excess_current_over_lifo" AND year in (2008, 2009).  Everything else is
# a distractor meant to tempt careless agents.
METRIC_ROWS: List[Tuple[int, int, str, float, str]] = [
    # (metric_id, note_id, metric_name, amount, unit)
    # 2006 disclosure (distractors)
    (100, 10, "excess_current_over_lifo", 1.5, "million_usd"),
    (101, 10, "lifo_provision",              1.2, "million_usd"),

    # 2007 disclosure (distractors)
    (110, 11, "excess_current_over_lifo", 0.0, "million_usd"),
    (111, 11, "lifo_provision",              0.0, "million_usd"),

    # 2008 disclosure – *needed*
    (120, 12, "excess_current_over_lifo", 6.1, "million_usd"),
    (121, 12, "lifo_provision",              43.9, "million_usd"),

    # 2009 disclosure – *needed*
    (130, 13, "excess_current_over_lifo", 50.0, "million_usd"),
    (131, 13, "lifo_provision",              12.0, "million_usd"),

    # 2010 disclosure (distractors)
    (140, 14, "excess_current_over_lifo", 55.3, "million_usd"),
    (141, 14, "fifo_reserve",                2.2, "million_usd"),
]

# commodity_cost_estimates distractor rows – not used by the solution path
COMMODITY_ROWS: List[Tuple[int, int, str, float]] = [
    # (id, fiscal_year, commodity, estimated_increase_pct)
    (1, 2008, "fruit",     4.2),
    (2, 2008, "pet food",  3.8),
    (3, 2009, "resin",     5.5),
    (4, 2009, "metals",    2.1),
    (5, 2010, "pulp",      1.9),
]

# ---------------------------------------------------------------------------
#                              BUILD FUNCTIONS
# ---------------------------------------------------------------------------

def build_db(db_path: Path) -> None:
    """Create the SQLite DB (overwriting if it already exists)."""
    if db_path.exists():
        db_path.unlink()  # start fresh each time for determinism

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.executescript(SCHEMA_SQL)

        # ------------------------------------------------------------------
        # Insert disclosure_documents rows
        # ------------------------------------------------------------------
        cur.executemany(
            "INSERT INTO disclosure_documents(document_id, fiscal_year, doc_type) VALUES (?, ?, ?);",
            DOCUMENT_ROWS,
        )

        # Insert inventory_notes rows
        cur.executemany(
            "INSERT INTO inventory_notes(note_id, document_id, note_section) VALUES (?, ?, ?);",
            NOTE_ROWS,
        )

        # Insert inventory_metrics rows
        cur.executemany(
            "INSERT INTO inventory_metrics(metric_id, note_id, metric_name, amount, unit) VALUES (?, ?, ?, ?, ?);",
            METRIC_ROWS,
        )

        # Insert distractor commodity rows
        cur.executemany(
            "INSERT INTO commodity_cost_estimates(id, fiscal_year, commodity, estimated_increase_pct) VALUES (?, ?, ?, ?);",
            COMMODITY_ROWS,
        )

        conn.commit()

# ---------------------------------------------------------------------------
#                                   CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)
    print(f"Augmented synthetic DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
