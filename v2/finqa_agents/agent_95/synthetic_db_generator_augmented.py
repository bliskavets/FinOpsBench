import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
An *augmented* version of the synthetic database generator that creates a more
complex schema than the minimal one used in the basic environment.  The goal
is to keep the information required to answer the target question while adding
additional tables/rows that can potentially distract an uninformed agent.

Schema (v2):
=============
1. rent_categories  (dimension table)
   - id      INTEGER PRIMARY KEY
   - name    TEXT UNIQUE NOT NULL        -- e.g. "percentage", "base", "other"

2. rent_amounts      (fact table)
   - id              INTEGER PRIMARY KEY
   - year            INTEGER NOT NULL                 -- fiscal year (e.g. 2001)
   - category_id     INTEGER NOT NULL                 -- FK -> rent_categories.id
   - amount_thousands INTEGER NOT NULL                -- stored in *thousands of $*
   - source_note     TEXT                             -- textual justification / noise

   FOREIGN KEY(category_id) REFERENCES rent_categories(id)

3. misc_financials  (completely irrelevant noise table)
   - fiscal_year     INTEGER
   - metric          TEXT
   - value           REAL

Data Populated
==============
* rent_categories: three categories → (1) percentage, (2) base, (3) additional.

* rent_amounts:
    - True, *relevant* rows (category = "percentage") for 2001-2003 with the
      exact figures from the scenario narrative.
    - Many *irrelevant* rows for other categories and/or years to increase the
      search space for an agent.

* misc_financials: randomly generated key/value data that is totally useless
  for the task but further enlarges the DB.

The database is stored (by default) in a file called `synthetic_finance.db` (or
whatever is passed via `--output`).
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Create all tables for the augmented schema."""
    cur = conn.cursor()

    # Dimension table: rent categories
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rent_categories (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    # Fact table: rent amounts per year & category
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rent_amounts (
            id               INTEGER PRIMARY KEY,
            year             INTEGER NOT NULL,
            category_id      INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            source_note      TEXT,
            FOREIGN KEY (category_id) REFERENCES rent_categories(id)
        )
        """
    )

    # A completely unrelated table to add noise
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS misc_financials (
            fiscal_year INTEGER,
            metric      TEXT,
            value       REAL
        )
        """
    )

    conn.commit()


def populate_rent_categories(conn: sqlite3.Connection) -> None:
    """Insert the three rent categories (percentage/base/additional)."""
    categories = [
        (1, "percentage"),
        (2, "base"),
        (3, "additional"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO rent_categories (id, name) VALUES (?, ?)", categories
    )
    conn.commit()


def populate_rent_amounts(conn: sqlite3.Connection) -> None:
    """Populate rent_amounts with both relevant and irrelevant rows."""
    cur = conn.cursor()

    # Relevant rows (category = percentage)
    relevant_rows = [
        # year, category_id, amount_thousands, source_note
        (2003, 1, 3662000, "figure from scenario (percentage rent)"),
        (2002, 1, 1832000, "figure from scenario (percentage rent)"),
        (2001, 1, 2157000, "figure from scenario (percentage rent)"),
    ]

    # Irrelevant percentage-rent rows for other years (noise)
    noise_percentage_years = list(range(1995, 2010))
    for yr in noise_percentage_years:
        if yr in {2001, 2002, 2003}:
            continue  # already covered as relevant rows
        amount = random.randint(50000, 4000000)  # thousands of $
        relevant_rows.append(
            (yr, 1, amount, "synthetic noise – percentage rent")
        )

    # Rows for other categories (base, additional) across many years
    other_rows = []
    for yr in range(1998, 2011):
        for cat_id in (2, 3):
            amount = random.randint(100000, 8000000)  # thousands of $
            other_rows.append((yr, cat_id, amount, "synthetic noise (non-percentage)"))

    cur.executemany(
        """
        INSERT INTO rent_amounts (year, category_id, amount_thousands, source_note)
        VALUES (?, ?, ?, ?)
        """,
        relevant_rows + other_rows,
    )

    conn.commit()


def populate_misc_financials(conn: sqlite3.Connection) -> None:
    """Add useless financial metrics to further bloat the DB."""
    metrics = [
        "EBITDA",
        "OperatingIncome",
        "CashFlows",
        "NetDebt",
        "OccupancyRate",
    ]
    rows = []
    for yr in range(1995, 2011):
        for m in metrics:
            value = round(random.uniform(1.0, 1000.0), 2)
            rows.append((yr, m, value))

    conn.executemany(
        "INSERT INTO misc_financials (fiscal_year, metric, value) VALUES (?, ?, ?)", rows
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite DB."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Build DB
    with sqlite3.connect(args.output) as conn:
        create_schema(conn)
        populate_rent_categories(conn)
        populate_rent_amounts(conn)
        populate_misc_financials(conn)

    print(f"[augmented] Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
