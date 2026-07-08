import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic DB Generator
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that is sufficient for the task
# at hand.  The task only requires knowledge of the payment / receipt amounts
# (in millions) for several Entergy operating companies.  We therefore model a
# single table `company_payments` that stores the numeric payment amount for
# each company.  Additional complexity is introduced in later, augmented
# versions of the environment; for the initial version we only store the data
# strictly necessary to compute the requested percentage.
# -----------------------------------------------------------------------------

def create_schema_and_load_data(conn: sqlite3.Connection) -> None:
    """Create tables and insert synthetic data."""
    cur = conn.cursor()

    # 1.  Create the schema ----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_payments (
            company_name TEXT PRIMARY KEY,
            payment_real REAL                  -- positive for payment, negative for receipt
        )
        """
    )

    # 2.  Insert the synthetic data -------------------------------------------
    # The numbers mirror those disclosed in the scenario (in millions).
    data = [
        ("Entergy Louisiana", -6.3),   # receipt shown as ( $ 6.3 ) → -6.3
        ("Entergy Mississippi", 4.0),
        ("Entergy New Orleans", 0.4),
        ("Entergy Texas", 1.9),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO company_payments (company_name, payment_real) VALUES (?, ?)",
        data,
    )

    conn.commit()


def main(output_path: Path) -> None:
    # Ensure parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(str(output_path)) as conn:
        create_schema_and_load_data(conn)
    print(f"Synthetic finance database created at {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database for the Entergy payments scenario.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()
    main(args.output)
