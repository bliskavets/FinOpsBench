import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
==================================
Builds a *noisy* SQLite database that still contains the information required
for answering the question «What is the net income reported in 2008 (in
millions)?».  Compared to the minimal database, this version adds a handful of
extra tables/records in order to lengthen possible reasoning paths and to
provide tempting-but-irrelevant data for an LLM agent.

The key information remains the same:
    • Diluted EPS for 2008  →   -8.99
    • Weighted-average diluted shares for 2008  →   306.7 million

Net income (in millions) is therefore |-8.99| × 306.7 ≈ 2 757.2 million.
"""

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _exec_many(cur: sqlite3.Cursor, statement: str, rows):
    """Wrapper that simply calls cursor.executemany with *statement* and *rows*."""
    cur.executemany(statement, rows)

###############################################################################
# Schema builder                                                              #
###############################################################################

def build_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Drop any pre-existing objects so the generator is idempotent.
    # ---------------------------------------------------------------------
    for tbl in (
        "metric_values",
        "metric_definitions",
        "share_counts",
        "share_classes",
        "cash_flow_items",
    ):
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")

    # ---------------------------------------------------------------------
    # Create tables.
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE metric_definitions (
            metric_id    INTEGER PRIMARY KEY,
            metric_name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metric_values (
            metric_id    INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            value        REAL    NOT NULL,
            PRIMARY KEY (metric_id, fiscal_year),
            FOREIGN KEY (metric_id) REFERENCES metric_definitions(metric_id)
        );

        CREATE TABLE share_classes (
            share_class_id INTEGER PRIMARY KEY,
            class_name     TEXT UNIQUE NOT NULL
        );

        CREATE TABLE share_counts (
            share_class_id INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            share_type     TEXT NOT NULL,   -- e.g. "basic", "diluted"
            count_mil      REAL NOT NULL,   -- stored in *millions*
            PRIMARY KEY (share_class_id, fiscal_year, share_type),
            FOREIGN KEY (share_class_id) REFERENCES share_classes(share_class_id)
        );

        CREATE TABLE cash_flow_items (
            cf_id       INTEGER PRIMARY KEY,
            description TEXT,
            fiscal_year INTEGER,
            amount      REAL
        );
        """
    )

    # ---------------------------------------------------------------------
    #  Populate metric_definitions & metric_values
    # ---------------------------------------------------------------------
    metric_names = [
        "diluted_eps",
        "basic_eps",
        "revenue",
        "operating_income",
        "total_assets",
        "ebitda",
        "roe",
    ]
    _exec_many(cur, "INSERT INTO metric_definitions(metric_name) VALUES (?)", [(n,) for n in metric_names])

    # map name → id for convenience
    cur.execute("SELECT metric_id, metric_name FROM metric_definitions")
    metric_id_of = {name: mid for mid, name in cur.fetchall()}

    rows_metric_values = []

    # --- Diluted EPS (relevant) ---
    for yr, val in {2006: 8.69, 2007: 9.24, 2008: -8.99}.items():
        rows_metric_values.append((metric_id_of["diluted_eps"], yr, val))

    # --- Basic EPS (irrelevant) ---
    for yr, val in {2006: 8.89, 2007: 9.32, 2008: -8.99}.items():
        rows_metric_values.append((metric_id_of["basic_eps"], yr, val))

    # --- Other noisy KPI values ---
    for yr in (2006, 2007, 2008):
        rows_metric_values.extend(
            [
                (metric_id_of["revenue"], yr, 30000 + 1200 * (yr - 2006)),
                (metric_id_of["operating_income"], yr, 4200 + 200 * (yr - 2006)),
                (metric_id_of["total_assets"], yr, 150000 + 5000 * (yr - 2006)),
                (metric_id_of["ebitda"], yr, 5000 + 250 * (yr - 2006)),
                (metric_id_of["roe"], yr, 0.11 + 0.005 * (yr - 2006)),
            ]
        )

    _exec_many(cur, "INSERT INTO metric_values(metric_id, fiscal_year, value) VALUES (?,?,?)", rows_metric_values)

    # ---------------------------------------------------------------------
    #  share_classes  &  share_counts
    # ---------------------------------------------------------------------
    share_classes_rows = [
        (1, "common"),
        (2, "preferred"),  # distractor
    ]
    _exec_many(cur, "INSERT INTO share_classes(share_class_id, class_name) VALUES (?,?)", share_classes_rows)

    share_rows = []
    # common shares – both basic & diluted
    common_basic = {2006: 308.8, 2007: 316.3, 2008: 306.7}
    common_diluted = {2006: 315.9, 2007: 319.1, 2008: 306.7}
    for yr in common_basic:
        share_rows.append((1, yr, "basic", common_basic[yr]))
        share_rows.append((1, yr, "diluted", common_diluted[yr]))

    # preferred shares – junk data
    pref_basic = {2006: 20.0, 2007: 22.0, 2008: 24.0}
    pref_diluted = {2006: 20.5, 2007: 22.5, 2008: 24.5}
    for yr in pref_basic:
        share_rows.append((2, yr, "basic", pref_basic[yr]))
        share_rows.append((2, yr, "diluted", pref_diluted[yr]))

    _exec_many(
        cur,
        "INSERT INTO share_counts(share_class_id, fiscal_year, share_type, count_mil) VALUES (?,?,?,?)",
        share_rows,
    )

    # ---------------------------------------------------------------------
    #  cash_flow_items  – completely irrelevant but good for noise.
    # ---------------------------------------------------------------------
    cf_rows = [
        (1, "Operating cash flow", 2008, 4800.0),
        (2, "Investing cash flow", 2008, -1500.0),
        (3, "Financing cash flow", 2008, -1200.0),
        (4, "Operating cash flow", 2007, 5100.0),
        (5, "Operating cash flow", 2006, 5300.0),
    ]
    _exec_many(cur, "INSERT INTO cash_flow_items(cf_id, description, fiscal_year, amount) VALUES (?,?,?,?)", cf_rows)

    conn.commit()

###############################################################################
# CLI Entrypoint                                                              #
###############################################################################

def main() -> None:  # noqa: D401
    """Build the augmented SQLite DB and write it to --output."""

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        build_schema(conn)
        print(f"Augmented synthetic DB successfully written to {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
