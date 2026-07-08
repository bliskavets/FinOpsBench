import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic database generator for the finance R&D cost scenario
# ---------------------------------------------------------------------------
# The database structure is intentionally kept minimal for the *initial* (non-augmented)
# version.  It contains exactly the information an agent would need to
# calculate the percentage change in R&D costs for the project "arcalyst ae"
# between 2008 and 2009.
# ---------------------------------------------------------------------------
# Schema
#   research_development_costs(
#       project_name TEXT,
#       year          INTEGER,
#       cost_millions REAL,
#       PRIMARY KEY (project_name, year)
#   )
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS research_development_costs;")
    cur.execute(
        """
        CREATE TABLE research_development_costs (
            project_name   TEXT NOT NULL,
            year           INTEGER NOT NULL,
            cost_millions  REAL NOT NULL,
            PRIMARY KEY (project_name, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic rows that reflect the numbers in the scenario table."""
    rows = [
        ("arcalyst ae", 2008, 39.2),
        ("arcalyst ae", 2009, 67.7),

        # Additional rows for realism (not strictly needed for answer)
        ("vegf trap-eye", 2008, 82.7),
        ("vegf trap-eye", 2009, 109.8),
        ("aflibercept",  2008, 32.1),
        ("aflibercept",  2009, 23.3),
        ("regn88",       2008, 21.4),
        ("regn88",       2009, 36.9),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO research_development_costs (project_name, year, cost_millions) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the R&D cost scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
