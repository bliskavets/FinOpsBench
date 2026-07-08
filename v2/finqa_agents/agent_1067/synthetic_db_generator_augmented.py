import argparse
import sqlite3
from random import uniform

"""
Augmented synthetic database generator (fixed version).

Primary fix:
    • Ensure that any pre-existing tables from the *initial* simple schema
      are dropped so that the augmented schema (which introduces `division_id`
      and `metric_id` foreign-key columns) can be created cleanly.  Without
      dropping the old `financials` table, the previous 3-column layout
      (metric_name, year, value) would clash with our 4-column design and
      trigger an `sqlite3.OperationalError` when we attempt to insert
      `division_id`.
"""

DIVISIONS = [
    "Local Consumer Lending",  # target division
    "Corporate/Other",
    "Institutional Clients Group",
    "Global Wealth Management",
]

METRICS_NEEDED = [
    "net_interest_revenue",
    "total_revenues_net_interest_expense",
]

NOISE_METRICS = [
    "operating_expenses",
    "net_credit_losses",
    "provision_for_income_taxes",
    "average_assets",
    "return_on_tangible_equity",
]


def create_schema(conn: sqlite3.Connection) -> None:
    """(Re)create the augmented schema, wiping any previous one."""
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop legacy tables   (they may exist from the *simple* generator)
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;  -- drop in arbitrary order safely
        DROP TABLE IF EXISTS financials;
        DROP TABLE IF EXISTS divisions;
        DROP TABLE IF EXISTS metrics;
        PRAGMA foreign_keys = ON;
        """
    )

    # ------------------------------------------------------------------
    # Build fresh schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE divisions (
            division_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            division_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financials (
            division_id INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (division_id, metric_id, year),
            FOREIGN KEY (division_id) REFERENCES divisions(division_id) ON DELETE CASCADE,
            FOREIGN KEY (metric_id)   REFERENCES metrics(metric_id)   ON DELETE CASCADE
        );
        """
    )
    conn.commit()


def seed_reference_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert divisions
    cur.executemany(
        "INSERT INTO divisions (division_name) VALUES (?);",
        [(d,) for d in DIVISIONS],
    )

    # Insert metrics (needed + noise)
    all_metrics = METRICS_NEEDED + NOISE_METRICS
    cur.executemany(
        "INSERT INTO metrics (metric_name) VALUES (?);",
        [(m,) for m in all_metrics],
    )
    conn.commit()


def _get_division_id(conn: sqlite3.Connection, name: str) -> int:
    row = conn.execute("SELECT division_id FROM divisions WHERE division_name = ?;", (name,)).fetchone()
    if row is None:
        raise ValueError(f"Division '{name}' missing after seeding.")
    return int(row[0])


def _get_metric_id(conn: sqlite3.Connection, name: str) -> int:
    row = conn.execute("SELECT metric_id FROM metrics WHERE metric_name = ?;", (name,)).fetchone()
    if row is None:
        raise ValueError(f"Metric '{name}' missing after seeding.")
    return int(row[0])


def populate_financials(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ---- true rows needed for answer ----------------------------------
    lcl_id = _get_division_id(conn, "Local Consumer Lending")
    nir_id = _get_metric_id(conn, "net_interest_revenue")
    total_rev_id = _get_metric_id(conn, "total_revenues_net_interest_expense")

    true_rows = [
        (lcl_id, nir_id, 2010, 13831.0),
        (lcl_id, total_rev_id, 2010, 15826.0),
        (lcl_id, nir_id, 2009, 12995.0),
        (lcl_id, nir_id, 2008, 17136.0),
        (lcl_id, total_rev_id, 2009, 17765.0),
        (lcl_id, total_rev_id, 2008, 23498.0),
    ]

    cur.executemany(
        """
        INSERT INTO financials (division_id, metric_id, year, value)
        VALUES (?, ?, ?, ?);
        """,
        true_rows,
    )

    # ---- decoy rows ----------------------------------------------------
    other_division_ids = [_get_division_id(conn, d) for d in DIVISIONS if d != "Local Consumer Lending"]
    all_metric_ids = [_get_metric_id(conn, m) for m in METRICS_NEEDED + NOISE_METRICS]

    decoy_rows = []
    for div_id in other_division_ids:
        for metric_id in all_metric_ids:
            for yr in range(2008, 2013):
                val = round(uniform(500.0, 50000.0), 2)
                decoy_rows.append((div_id, metric_id, yr, val))

    # noise metrics for LCL
    lcl_noise_ids = [_get_metric_id(conn, m) for m in NOISE_METRICS]
    for metric_id in lcl_noise_ids:
        for yr in range(2008, 2013):
            val = round(uniform(1000.0, 60000.0), 2)
            decoy_rows.append((lcl_id, metric_id, yr, val))

    cur.executemany(
        "INSERT INTO financials (division_id, metric_id, year, value) VALUES (?, ?, ?, ?);",
        decoy_rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination SQLite file (will be overwritten if exists).",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    create_schema(conn)
    seed_reference_tables(conn)
    populate_financials(conn)

    conn.close()


if __name__ == "__main__":
    main()
