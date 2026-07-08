import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create a synthetic SQLite database with the minimal schema
    required to answer the question about *segment income* percentage
    change between 2018 and 2019.
    """
    # Remove existing DB so we always start clean when generator is rerun
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    # One table capturing yearly financial metrics.  A unique constraint
    # on (metric, year) guarantees there is at most one record per metric
    # per fiscal year.
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            metric       TEXT NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            amount_mil   REAL NOT NULL,
            PRIMARY KEY (metric, fiscal_year)
        );
        """
    )

    # ------------------------------------------------------------------
    # Synthetic data population – only the rows strictly required to
    # answer the benchmark question are inserted.  Additional rows can be
    # added later in the *augmented* generator.
    # Amounts are stored *in millions* exactly as presented in the source
    # table – any formatting (dollar signs / thousands separators) has
    # been stripped.
    # ------------------------------------------------------------------
    rows = [
        ("net sales",       2019, 18289.0),
        ("net sales",       2018, 16285.1),
        ("segment income",  2019, 1790.2),
        ("segment income",  2018, 1707.6),
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (metric, fiscal_year, amount_mil) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the benchmark.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
