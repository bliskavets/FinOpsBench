import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal sqlite database containing only the
    information required to compute the share (percentage) of the
    labour-related deemed claim within the total re-organisation items
    (net) for fiscal-year 2013.
    """

    # Start from a clean slate so that re-running the generator yields
    # the same deterministic result each time.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    #   Schema definition
    # ------------------------------------------------------------------
    # Store individual re-organisation items (amounts in millions USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reorg_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Store pre-computed totals for convenience (also in millions USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reorg_totals (
            fiscal_year INTEGER PRIMARY KEY,
            total_amount_millions REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    #   Populate 2013 data set – this is all that is needed to solve the
    #   benchmark question.
    # ------------------------------------------------------------------
    items_2013 = [
        (2013, "labor-related deemed claim", 1733),
        (2013, "aircraft and facility financing renegotiations and rejections", 325),
        (2013, "fair value of conversion discount", 218),
        (2013, "professional fees", 199),
        (2013, "other", 180),
    ]

    cur.executemany(
        """INSERT INTO reorg_items (fiscal_year, item_name, amount_millions)
            VALUES (?, ?, ?);""",
        items_2013,
    )

    # Total row
    cur.execute(
        "INSERT INTO reorg_totals (fiscal_year, total_amount_millions) VALUES (?, ?);",
        (2013, 2655),
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point – note that the evaluation harness passes `--db_path`.
# To remain backward-compatible with earlier iterations we also accept
# the legacy `--output` flag as an alias.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic sqlite DB for the financial QA benchmark.")
    parser.add_argument(
        "--db_path",
        "--output",  # legacy alias expected by older versions of the script
        dest="db_path",
        default="synthetic_finance.db",
        help="Filesystem path where the sqlite database will be created",
    )
    args = parser.parse_args()

    create_database(args.db_path)


if __name__ == "__main__":
    main()
