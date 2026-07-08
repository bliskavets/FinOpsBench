import argparse
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic DB Generator (Augmented Version)
# ------------------------------------------
# This script creates a richer SQLite database than the minimal version that
# was sufficient for answering the question.  The augmented DB is purposely
# more complex so that an agent has to navigate multiple tables (snapshots and
# movements) and ignore unrelated liability types to arrive at the correct
# answer.
###############################################################################


def _create_tables(cursor: sqlite3.Cursor) -> None:
    """Create the tables used in the augmented finance database."""
    # Drop if they already exist so reruns start fresh
    cursor.execute("DROP TABLE IF EXISTS liability_snapshots")
    cursor.execute("DROP TABLE IF EXISTS liability_movements")

    # Table that stores point-in-time balances for different liability types
    cursor.execute(
        """
        CREATE TABLE liability_snapshots (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            liability_type  TEXT    NOT NULL,
            snapshot_date   TEXT    NOT NULL,   -- ISO date YYYY-MM-DD
            balance         INTEGER NOT NULL    -- in millions USD
        )
        """
    )

    # Table that stores year-level movements (charges, cash spent, etc.)
    cursor.execute(
        """
        CREATE TABLE liability_movements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            liability_type  TEXT    NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            movement_type   TEXT    NOT NULL,   -- e.g., charges_net, cash_spent
            amount          INTEGER NOT NULL    -- signed value, in millions USD
        )
        """
    )


def _insert_exit_cost_records(cursor: sqlite3.Cursor) -> None:
    """Insert the records that are actually required to solve the task, plus
    some distractors to make the DB harder to traverse."""

    # ------------------------------------------------------------------
    # 1) Snapshots for the relevant liability type "exit_cost"
    # ------------------------------------------------------------------
    snapshots: List[Tuple[str, str, int]] = [
        ("exit_cost", "2013-12-31", 308),   # Opening balance for 2014
        ("exit_cost", "2014-06-30", 275),   # Mid-year distractor
        ("exit_cost", "2014-12-31", 270),   # Closing balance 2014
        ("exit_cost", "2015-01-01", 270),   # Convenience opening 2015
        ("exit_cost", "2015-12-31", 54),    # Closing 2015
    ]
    cursor.executemany(
        """
        INSERT INTO liability_snapshots (liability_type, snapshot_date, balance)
        VALUES (?, ?, ?)
        """,
        snapshots,
    )

    # ------------------------------------------------------------------
    # 2) Year-level movements that reconcile opening ➜ closing balances
    # ------------------------------------------------------------------
    movements: List[Tuple[str, int, str, int]] = [
        # 2014 movements for exit_cost (true signal the agent must use)
        ("exit_cost", 2014, "charges_net", 391),
        ("exit_cost", 2014, "cash_spent", -360),
        ("exit_cost", 2014, "currency_other", -69),

        # 2015 movements for exit_cost (distractor)
        ("exit_cost", 2015, "charges_net", 68),
        ("exit_cost", 2015, "cash_spent", -232),
        ("exit_cost", 2015, "currency_other", -52),
    ]
    cursor.executemany(
        """
        INSERT INTO liability_movements (liability_type, fiscal_year, movement_type, amount)
        VALUES (?, ?, ?, ?)
        """,
        movements,
    )


def _insert_distractor_liability(cursor: sqlite3.Cursor) -> None:
    """Add an entirely unrelated liability type to mislead naive agents."""
    snapshots: List[Tuple[str, str, int]] = [
        ("pension", "2013-12-31", 1020),
        ("pension", "2014-12-31", 1055),
        ("pension", "2015-12-31", 1102),
    ]
    cursor.executemany(
        """
        INSERT INTO liability_snapshots (liability_type, snapshot_date, balance)
        VALUES (?, ?, ?)
        """,
        snapshots,
    )

    movements: List[Tuple[str, int, str, int]] = [
        ("pension", 2014, "service_cost", 55),
        ("pension", 2014, "benefits_paid", -20),
        ("pension", 2015, "service_cost", 60),
        ("pension", 2015, "benefits_paid", -13),
    ]
    cursor.executemany(
        """
        INSERT INTO liability_movements (liability_type, fiscal_year, movement_type, amount)
        VALUES (?, ?, ?, ?)
        """,
        movements,
    )


###############################################################################
# Public entry point
###############################################################################

def create_augmented_db(db_path: str) -> None:
    """Create the augmented synthetic database at *db_path*."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_tables(cur)
    _insert_exit_cost_records(cur)
    _insert_distractor_liability(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with distractors.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic DB successfully written to {args.output}")


if __name__ == "__main__":
    main()
