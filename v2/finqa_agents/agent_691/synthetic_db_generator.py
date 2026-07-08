import sqlite3
import argparse
import os

"""Synthetic Database Generator for Finance Scenario
This script creates a small SQLite database containing after-tax earnings from joint
ventures for several fiscal years together with a short textual description of
the key factors that affected the results in that year.  These data are the
minimum needed to answer the question about the percentage reduction in earnings
primarily driven by increased consumer spending at CPW and unfavourable foreign
currency exchange from HDJ.  The factors string for fiscal 2014 explicitly
mentions those drivers so that downstream tools can locate the correct fiscal
year in a multi-hop fashion (first identify the year from the description, then
retrieve the earnings figures for that year and the preceding year).
"""

DATA = [
    # (fiscal_year, earnings_million, drivers)
    (2012, 109.0, "solid volume growth at CPW and favourable FX at HDJ"),
    (2013, 99.0, "stable performance with minor portfolio mix changes"),
    (
        2014,
        90.0,
        "decrease primarily driven by increased consumer spending at CPW and unfavorable foreign currency exchange from HDJ",
    ),
    # Extra distracting rows – not needed to answer the main question but make the DB look realistic
    (2015, 92.5, "ongoing restructuring costs and commodity inflation"),
]


def create_database(path: str):
    # Ensure parent dir exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Remove pre-existing DB if any so script is idempotent
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE joint_venture_after_tax_earnings (
            fiscal_year INTEGER PRIMARY KEY,
            earnings_million REAL NOT NULL,
            drivers TEXT
        );
        """
    )

    cur.executemany(
        "INSERT INTO joint_venture_after_tax_earnings VALUES (?,?,?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
