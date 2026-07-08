import argparse
import sqlite3
import os


def create_database(db_path: str) -> None:
    """Create a minimal SQLite database with contractual obligation data needed
    to calculate the requested percentage.

    Schema
    ------
    obligations(
        id INTEGER PRIMARY KEY,
        obligation_type TEXT UNIQUE,
        total INTEGER,          -- total amount (same unit as in source, e.g., thousands USD)
        due_lt_1yr INTEGER,     -- amount due in less than 1 year
        due_1_3yrs INTEGER,     -- amount due in 1-3 years
        due_3_5yrs INTEGER,     -- amount due in 3-5 years
        due_gt_5yrs INTEGER     -- amount due in more than 5 years
    )
    """
    # Remove existing DB if it exists so the script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE obligations (
            id INTEGER PRIMARY KEY,
            obligation_type TEXT UNIQUE,
            total INTEGER,
            due_lt_1yr INTEGER,
            due_1_3yrs INTEGER,
            due_3_5yrs INTEGER,
            due_gt_5yrs INTEGER
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert the synthetic data derived from the scenario
    # ------------------------------------------------------------------
    data = [
        (
            "operating leases",  # obligation_type
            37899,               # total
            5320,                # due_lt_1yr
            10410,               # due_1_3yrs
            9371,                # due_3_5yrs
            12798                # due_gt_5yrs
        ),
        (
            "total",            # consolidated total row (mirrors example)
            37899,
            5320,
            10410,
            9371,
            12798
        )
    ]

    cur.executemany(
        """
        INSERT INTO obligations (
            obligation_type,
            total,
            due_lt_1yr,
            due_1_3yrs,
            due_3_5yrs,
            due_gt_5yrs
        ) VALUES (?,?,?,?,?,?);
        """,
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")