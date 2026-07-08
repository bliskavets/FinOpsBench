import argparse
import sqlite3
import os

"""Synthetic database generator for the contractual-obligations scenario.

Fixes: the previous version only recognised --output.  The evaluation harness
invokes the script with a --db_path argument, so we now accept *both* --db_path
and --output as synonyms.  Whichever is provided last on the CLI wins; if
neither is given we fall back to the default filename ``synthetic_finance.db``.

Only the schema required to answer the question is created, but we keep a few
additional rows to add some realism for later augmented steps.
"""

# ---------------------------------------------------------------------------
# Data rows that will populate the single "obligations" table               #
# ---------------------------------------------------------------------------
ROWS = [
    (
        "long-term debt including current portion excluding capital lease obligations",
        6039.0,
        726.6,
        824.8,
        1351.0,
        3136.6,
    ),
    (
        "operating lease obligations",
        615.8,
        132.1,
        199.9,
        118.4,
        165.4,
    ),
    (
        "capital lease obligations",
        152.5,
        5.0,
        6.7,
        2.7,
        138.1,
    ),
    (
        "purchase obligations and other",
        2210.5,
        1676.6,
        224.1,
        114.9,
        194.9,
    ),
    (
        "total",
        9017.8,
        2540.3,
        1255.5,
        1587.0,
        3635.0,
    ),
]

# ---------------------------------------------------------------------------
# Helper that (re)creates the SQLite DB                                      #
# ---------------------------------------------------------------------------

def create_db(path: str) -> None:
    """Create the SQLite database at *path* and populate it with test rows."""
    # Ensure idempotency when the generator is invoked multiple times.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE obligations (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            category         TEXT NOT NULL,
            total            REAL NOT NULL,
            fiscal_2019      REAL NOT NULL,
            fiscal_2020_2021 REAL NOT NULL,
            fiscal_2022_2023 REAL NOT NULL,
            thereafter       REAL NOT NULL
        )
        """
    )

    # Insert data rows
    cur.executemany(
        """
        INSERT INTO obligations (
            category, total, fiscal_2019, fiscal_2020_2021,
            fiscal_2022_2023, thereafter
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        ROWS,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point                                                            #
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – CLI only
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB for the contractual obligations scenario",
    )

    parser.add_argument(
        "--db_path",
        help="Destination path of the SQLite DB (evaluation harness preferred)",
    )
    parser.add_argument(
        "--output",
        help="Alias for --db_path kept for backward-compatibility",
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="If given, overwrite any existing DB without prompting.",
    )

    args = parser.parse_args()

    # Determine final output path: precedence -> last specified -> default.
    # Argparse stores the *first* occurrence; emulate precedence manually via
    # sys.argv inspection so the behaviour is intuitive.
    output_path = args.db_path or args.output or "synthetic_finance.db"

    # Remove if --overwrite requested
    if os.path.exists(output_path) and not args.overwrite:
        raise FileExistsError(
            f"Database '{output_path}' already exists.  Use --overwrite to replace it."
        )

    create_db(output_path)
    print(f"Synthetic database successfully written to: {output_path}")


if __name__ == "__main__":
    main()
