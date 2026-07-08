import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def create_connection(db_file: str) -> sqlite3.Connection:
    """Establish a connection to a SQLite database (creates it if missing)."""
    conn = sqlite3.connect(db_file)
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create a slightly more elaborate schema than the minimal version.

    Tables
    ------
    quarterly_balances
        Holds closing balances at the end of each fiscal quarter for every
        year we care about.  The answer to the target question is hidden in
        the rows where quarter == 4.

    executive_salaries
        Irrelevant table added solely to increase the search-space for an
        agentic model (possible distraction).
    """
    cur = conn.cursor()

    # Main table used (but not obviously so) to derive year-end balances
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_balances (
            year    INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            balance INTEGER NOT NULL,                 -- amount in thousands
            PRIMARY KEY (year, quarter)
        );
        """
    )

    # A decoy table – completely unnecessary for the real calculation
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS executive_salaries (
            exec_id   INTEGER PRIMARY KEY,
            name      TEXT,
            year      INTEGER,
            salary_k  INTEGER
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data generation helpers
# ---------------------------------------------------------------------------

def interpolate_quarters(year_end_balance: int) -> List[int]:
    """Generate synthetic quarterly balances so that Q4 equals *year_end_balance*.

    The other quarters are simple scaled versions purely for synthetic
    purposes; ratios chosen to give a monotonically increasing pattern.
    """
    q4 = year_end_balance
    # Simple linear-ish progression toward Q4
    q1 = int(round(q4 * 0.75))
    q2 = int(round(q4 * 0.85))
    q3 = int(round(q4 * 0.93))
    return [q1, q2, q3, q4]


def populate_quarterly_balances(conn: sqlite3.Connection):
    """Populate the *quarterly_balances* table with synthetic data."""

    # Ground-truth year-end (Q4) balances sourced from the original scenario
    year_end_truth = {
        2007: 756_703,
        2008: 846_258,
        2009: 938_087,
        2010: 1_035_204,
        # a couple of extra years to create noise
        2011: 1_101_000,
        2012: 1_166_500,
    }

    rows: List[Tuple[int, int, int]] = []
    for year, q4_balance in year_end_truth.items():
        balances = interpolate_quarters(q4_balance)
        for quarter, bal in enumerate(balances, start=1):
            rows.append((year, quarter, bal))

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO quarterly_balances(year, quarter, balance)
        VALUES(?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def populate_decoy_data(conn: sqlite3.Connection):
    """Fill the *executive_salaries* table with irrelevant rows."""
    sample_execs = [
        (1, "Alice Stone", 2010, 850),
        (2, "Bob Granite", 2010, 920),
        (3, "Carol Quartz", 2011, 940),
        (4, "Dave Feldspar", 2012, 980),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO executive_salaries(exec_id, name, year, salary_k)
        VALUES(?, ?, ?, ?);
        """,
        sample_execs,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with distractor tables."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()

    # Ensure target directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_quarterly_balances(conn)
        populate_decoy_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
