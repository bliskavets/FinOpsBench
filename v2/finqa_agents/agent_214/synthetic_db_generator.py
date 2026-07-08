import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB generator (step 2)
--------------------------------
Creates a minimal SQLite database that contains the figures necessary to
compute the percentage of the net retail‐revenue change that is
attributable to the Volume/Weather variance.

Schema
------
revenue_variances
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    category        TEXT    -- description of the variance line item
    amount_millions REAL    -- variance amount (positive / negative)

Only the two line items that are required for the calculation are
inserted at this stage: Base Revenue and Volume/Weather.  Additional
irrelevant line items will be added later in the *augmented* generator.
"""

def generate_database(output_path: Path) -> None:
    # Ensure parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove any existing file to start fresh
    if output_path.exists():
        output_path.unlink()

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE revenue_variances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Insert the two required line items
    variances = [
        ("Base Revenue", 7.9),
        ("Volume/Weather", 4.5),
    ]
    cur.executemany(
        "INSERT INTO revenue_variances (category, amount_millions) VALUES (?, ?);",
        variances,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    generate_database(Path(args.output))


if __name__ == "__main__":
    main()
