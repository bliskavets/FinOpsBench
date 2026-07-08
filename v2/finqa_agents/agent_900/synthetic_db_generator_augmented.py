import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator.

The original (non-augmented) environment stored both identifying fields and
metrics in a single table.  To make the reasoning path longer we now split the
schema into two linked tables (a tiny star schema) and add a completely
irrelevant decoy table.  All numeric values are identical to the disclosure in
the scenario so the correct answer remains the same, but it now requires two
hops to retrieve the data (record → metric).
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _connect(db_file: Path) -> sqlite3.Connection:
    """Return a connection with Row factory for dict-like access."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Main generation routine
# ---------------------------------------------------------------------------

def generate_augmented_db(output: Path) -> None:
    """Create the SQLite DB at *output*, replacing any existing file."""
    if output.exists():
        output.unlink()

    conn = _connect(output)
    cur = conn.cursor()

    # 1. Create schema ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE rsu_records (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            row_label  TEXT NOT NULL,
            as_of_date TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rsu_metrics (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            rsu_record_id   INTEGER NOT NULL,
            metric_name     TEXT NOT NULL,
            metric_value    REAL NOT NULL,
            FOREIGN KEY (rsu_record_id) REFERENCES rsu_records(id)
        );
        """
    )

    # Irrelevant decoy table (adds noise)
    cur.execute(
        """
        CREATE TABLE peer_group_returns (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            peer_symbol   TEXT NOT NULL,
            report_date   TEXT NOT NULL,
            total_return  REAL NOT NULL
        );
        """
    )

    # 2. Populate rsu_records ----------------------------------------------
    record_rows = [
        ("nonvested",  "2008-12-31"),
        ("granted",     None),
        ("vested",      None),
        ("forfeited",   None),
        ("nonvested",  "2009-12-31"),  # target row
    ]

    cur.executemany(
        "INSERT INTO rsu_records (row_label, as_of_date) VALUES (?, ?);",
        record_rows,
    )

    # Fetch ids so we can insert metrics
    cur.execute("SELECT id, row_label, as_of_date FROM rsu_records;")
    id_map = {(row["row_label"], row["as_of_date"]): row["id"] for row in cur.fetchall()}

    metric_rows = [
        # 2008 non-vested
        (id_map[("nonvested", "2008-12-31")], "units_thousands", 1188.0),
        (id_map[("nonvested", "2008-12-31")], "fair_value",      19.65),

        # granted
        (id_map[("granted", None)], "units_thousands", 420.0),
        (id_map[("granted", None)], "fair_value",      38.16),

        # vested
        (id_map[("vested", None)], "units_thousands", -79.0),
        (id_map[("vested", None)], "fair_value",      21.30),

        # forfeited
        (id_map[("forfeited", None)], "units_thousands", -114.0),
        (id_map[("forfeited", None)], "fair_value",      17.28),

        # TARGET row 2009 non-vested
        (id_map[("nonvested", "2009-12-31")], "units_thousands", 1415.0),
        (id_map[("nonvested", "2009-12-31")], "fair_value",      25.24),
    ]

    cur.executemany(
        """
        INSERT INTO rsu_metrics (rsu_record_id, metric_name, metric_value)
        VALUES (?, ?, ?);
        """,
        metric_rows,
    )

    # 3. Insert decoy peer-group data --------------------------------------
    decoy_rows = [
        ("COMP1", "2009-12-31", 12.5),
        ("COMP2", "2009-12-31", 8.3),
        ("COMP3", "2009-12-31", -2.1),
        ("COMP1", "2008-12-31", 15.0),
    ]
    cur.executemany(
        "INSERT INTO peer_group_returns (peer_symbol, report_date, total_return) VALUES (?, ?, ?);",
        decoy_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        type=Path,
        default="synthetic_finance.db",
        help="SQLite DB file to create",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    args.output.parent.mkdir(parents=True, exist_ok=True)

    generate_augmented_db(args.output)


if __name__ == "__main__":
    main()
