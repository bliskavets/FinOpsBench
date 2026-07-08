import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator.py
Step-2 – create the *minimal* SQLite database that contains just enough
information to be able to derive the answer to the question:
    "What was the loss on datacenter and related legal fees in 2015 (in
    million USD)?"

The logic that links the stored data to the target answer is the following:
1.  The table printed in the scenario gives the *year-over-year change* for
    the expense line "loss on datacenter and related legal fees" between 2016
    and 2015.  The YoY change is –28.6 million USD (negative, meaning the
    2016 P&L bears that amount).
2.  Elsewhere in the narrative it is stated that the datacenter loss is
    amortised over five years.  Hence only 1/5 of the original loss appears in
    2016.
3.  Therefore, the original 2015 loss equals 5 × 28.6 = 143 million USD.

To let future tools retrieve this information in two hops, we store:
    • Table `expense_changes` holding the YoY change value.
    • Table `amortization_policies` holding the number of years over which the
      loss is amortised.
A simple join of both tables (or two separate tool calls) gives everything one
needs to compute the 2015 amount.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Expense year-over-year changes between 2016 and 2015
    cur.execute(
        """
        CREATE TABLE expense_changes (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category        TEXT NOT NULL,
            yoy_change_musd REAL NOT NULL,
            pct_of_2015_opx REAL
        );
        """
    )

    # Amortisation policy (number of years the loss is spread over)
    cur.execute(
        """
        CREATE TABLE amortization_policies (
            category            TEXT PRIMARY KEY,
            amortization_years  INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert various expense lines to add some noise.
    expense_rows = [
        ("loss on datacenter and related legal fees", -28.6, 2.0),
        ("professional fees and outside services", 24.4, 2.0),
        ("foreign currency exchange rate fluctuation", 13.2, 1.0),
        ("licensing and other fee agreements", 12.0, 1.0),
        ("reorganization severance and retirement costs", -8.1, -1.0),
        ("real estate taxes and fees", -10.0, -1.0),
        ("other expenses net", -5.7, None),
    ]
    cur.executemany(
        """
        INSERT INTO expense_changes (category, yoy_change_musd, pct_of_2015_opx)
        VALUES (?, ?, ?);
        """,
        expense_rows,
    )

    # Amortisation policies – only a subset of categories have one. Others
    # will default to 1 (i.e. entirely recognised in the year of the change).
    policy_rows = [
        ("loss on datacenter and related legal fees", 5),
        ("licensing and other fee agreements", 3),
    ]
    cur.executemany(
        """
        INSERT INTO amortization_policies (category, amortization_years)
        VALUES (?, ?);
        """,
        policy_rows,
    )

    conn.commit()


def build_database(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # recreate from scratch each time
    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB (minimal version)")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB will be written")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
