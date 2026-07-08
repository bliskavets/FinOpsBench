import argparse
import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic *augmented* finance DB generator
# ---------------------------------------------------------------------------
# The purpose of this generator is to create a database that still contains
# enough information to answer our target question – the average capital
# expenditures (CapEx) for 2011-2013 – but hides that information among a
# richer set of tables, metrics and years so that an agent needs to perform
# several hops (year → quarter → aggregation) to recover it.
# ---------------------------------------------------------------------------


CAPEX_QUARTERLY: List[Tuple[int, List[float]]] = [
    # (year, [q1, q2, q3, q4]) – values sum to the annual figures in the
    # original scenario (all expressed in millions)
    (2010, [13.5, 13.7, 13.9, 13.9]),            # 55.0 (distractor)
    (2011, [15.1, 15.3, 15.2, 15.6]),            # 61.2
    (2012, [19.7, 20.0, 20.2, 19.5]),            # 79.4
    (2013, [17.6, 17.4, 17.7, 17.9]),            # 70.6
    (2014, [18.0, 18.2, 18.1, 18.2]),            # 72.5 (distractor)
]

# Random (yet plausible) operating-expense figures – pure noise
OPEX_QUARTERLY: List[Tuple[int, List[float]]] = [
    (2011, [110.2, 112.7, 115.3, 118.4]),
    (2012, [120.1, 121.9, 124.0, 126.5]),
    (2013, [127.6, 129.4, 131.2, 133.1]),
]


def _ensure_dir(path: str):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)


def create_database(db_path: str):
    """Build an *augmented* SQLite database containing quarterly financial
    data for several metrics across multiple years.
    """
    _ensure_dir(db_path)

    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()

        # ------------------------------------------------------------------
        # Main fact table: one row per metric per quarter
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS quarterly_financials (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                year            INTEGER NOT NULL,
                quarter         INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
                metric          TEXT    NOT NULL,   -- e.g. 'CAPEX', 'OPEX'
                amount_million  REAL    NOT NULL,
                UNIQUE(year, quarter, metric)
            );
            """
        )

        # Clean for idempotency
        cur.execute("DELETE FROM quarterly_financials;")

        # Insert CapEx rows
        for year, quarters in CAPEX_QUARTERLY:
            for q_idx, amount in enumerate(quarters, start=1):
                cur.execute(
                    "INSERT INTO quarterly_financials(year, quarter, metric, amount_million) VALUES (?, ?, 'CAPEX', ?);",
                    (year, q_idx, amount),
                )

        # Insert OpEx rows (noise)
        for year, quarters in OPEX_QUARTERLY:
            for q_idx, amount in enumerate(quarters, start=1):
                cur.execute(
                    "INSERT INTO quarterly_financials(year, quarter, metric, amount_million) VALUES (?, ?, 'OPEX', ?);",
                    (year, q_idx, amount),
                )

        # ------------------------------------------------------------------
        # A lookup table that maps human-readable metric names to canonical
        # codes. This is *not* required to answer the current question but
        # adds additional complexity/noise to the schema so that agents must
        # reason about which tables / metrics are relevant.
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS metric_lookup (
                metric_code TEXT PRIMARY KEY,
                friendly_name TEXT NOT NULL
            );
            """
        )
        cur.execute("DELETE FROM metric_lookup;")
        lookup_rows = [
            ('CAPEX', 'Capital Expenditures'),
            ('OPEX', 'Operating Expenditures'),
            ('R&D',   'Research and Development'),
        ]
        cur.executemany("INSERT INTO metric_lookup(metric_code, friendly_name) VALUES (?, ?);", lookup_rows)

        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point so that the evaluation harness can invoke the generator
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    create_database(args.output)
