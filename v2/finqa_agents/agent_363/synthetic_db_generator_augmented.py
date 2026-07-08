import argparse
import sqlite3
import random
from pathlib import Path

def create_augmented_db(db_path: str):
    """Create a more elaborate synthetic financial database.

    The DB now stores each OCI component separately (and *not* the already-summed
    total). Irrelevant tables/rows are also inserted to increase the search
    space and make the environment harder for an agent to solve.
    """
    # Ensure parent directory exists and old DB is gone
    path_obj = Path(db_path)
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    if path_obj.exists():
        path_obj.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    #  A)  Table holding the individual accumulated-OCI components
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE oci_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            component TEXT NOT NULL,                -- e.g. 'foreign_currency_translation'
            value REAL NOT NULL                     -- value already net of tax & accumulated
        );
        """
    )

    # Insert *true* values that are needed to answer the task (FY 2005 & 2006)
    true_rows = [
        # ------------- FY-2005 -------------
        (2005, "foreign_currency_translation", 74.6),
        (2005, "pension_and_postretirement",   -169.9),
        (2005, "financial_derivatives",        -5.4),
        # ------------- FY-2006 -------------
        (2006, "foreign_currency_translation", 131.8),
        (2006, "pension_and_postretirement",   -161.9),
        (2006, "financial_derivatives",        0.6),
    ]

    # Add a handful of *distractor* rows that are NOT relevant to the answer
    distractor_rows = []
    for year in (2004, 2007, 2008):
        for comp in (
            "foreign_currency_translation",
            "pension_and_postretirement",
            "financial_derivatives",
            "equity_compensation",
        ):
            distractor_rows.append(
                (
                    year,
                    comp,
                    round(random.uniform(-200.0, 250.0), 1),  # random-ish number
                )
            )

    cur.executemany(
        "INSERT INTO oci_components (fiscal_year, component, value) VALUES (?,?,?);",
        true_rows + distractor_rows,
    )

    # ---------------------------------------------------------------------
    #  B)  Irrelevant revenue table (noise)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE revenues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            region TEXT NOT NULL,
            revenue REAL NOT NULL
        );
        """
    )

    regions = ["NA", "EU", "LATAM", "APAC"]
    revenue_rows = [
        (y, r, round(random.uniform(500.0, 2000.0), 2))
        for y in range(2004, 2009)
        for r in regions
    ]
    cur.executemany(
        "INSERT INTO revenues (fiscal_year, region, revenue) VALUES (?,?,?);",
        revenue_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with extra complexity"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the sqlite DB to be created",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()