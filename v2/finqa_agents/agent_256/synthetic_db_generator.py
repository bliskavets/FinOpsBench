import argparse
import sqlite3
from pathlib import Path

def generate_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the tables if they already exist (makes the script idempotent).
    cur.execute("DROP TABLE IF EXISTS capital_gain_distributions")
    cur.execute("DROP TABLE IF EXISTS metric_changes")

    # Base table that keeps raw dollar amounts for each year.
    cur.execute(
        """
        CREATE TABLE capital_gain_distributions (
            year INTEGER PRIMARY KEY,
            amount REAL               -- Dollar amount in millions (to mirror the report wording)
        )
        """
    )

    # Table that captures the change figures published in the report.
    # The report, for this metric, gives the absolute percentage change **inside parentheses**
    # and prefixes the column with a sign.  For 2008 vs 2007 the number shown is (16.5).
    # Hence we store that half-percentage here so that downstream logic must re-construct
    # the real percentage change.
    cur.execute(
        """
        CREATE TABLE metric_changes (
            metric TEXT,
            year_from INTEGER,
            year_to INTEGER,
            dollar_change REAL,       -- Change in dollars, with sign (2008-2007)
            percent_change_half REAL, -- The absolute % change number that appears in parentheses.
            PRIMARY KEY(metric, year_from, year_to)
        )
        """
    )

    # Insert the raw amounts (values are taken directly from the narrative / table snippet).
    cur.executemany(
        "INSERT INTO capital_gain_distributions (year, amount) VALUES (?, ?)",
        [
            (2007, 22.1),
            (2008, 5.6),
        ],
    )

    # Insert the change row exactly as presented: 2008 minus 2007 is ‑16.5; the figure (16.5)
    # in the report is only half of the full percentage swing, which learners will need to
    # interpret correctly later.
    cur.execute(
        """
        INSERT INTO metric_changes (metric, year_from, year_to, dollar_change, percent_change_half)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            "capital_gain_distributions_received",
            2007,
            2008,
            -16.5,
            16.5,
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite db to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    generate_db(db_path)


if __name__ == "__main__":
    main()
