import argparse
import sqlite3
from pathlib import Path


###############################################################################
# Synthetic database generator – *augmented* version                         #
###############################################################################
#
# This generator builds a richer schema than the minimal one so that the path
# to the correct answer requires multiple reasoning hops.  The key idea is
# that the year-end outstanding option balance must be reconstructed from an
# opening balance plus the yearly activity (granted, exercised, forfeited)
# rather than being stored directly.
#
# The schema intentionally includes additional data for years that are not
# needed to answer the target question so that an agent can potentially be
# distracted.
###############################################################################


def create_augmented_db(db_path: Path):
    """Create and populate the augmented SQLite database."""

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Core tables
    # ---------------------------------------------------------------------
    # Opening balances for each fiscal year (i.e., balance on 1-Jan of *year*)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS opening_balances (
            year INTEGER PRIMARY KEY,
            opening_balance INTEGER NOT NULL
        );
        """
    )

    # Year-specific activity
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS option_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            activity_type TEXT NOT NULL CHECK (activity_type IN ('granted','exercised','forfeited')),
            amount INTEGER NOT NULL,
            FOREIGN KEY (year) REFERENCES opening_balances(year)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Data (figures are taken from the scenario table where available; 2005
    # is complemented with internally consistent synthetic numbers so the
    # closing balance matches 12,643,761).
    # ---------------------------------------------------------------------

    opening_data = [
        # year, opening_balance (balance on 1-Jan)
        (2005, 11_500_000),      # synthetic – chosen to make year-end balance correct
        (2006, 12_643_761),      # equals closing 2005
        (2007, 11_752_521),      # equals closing 2006 (per scenario)
        (2008, 11_270_815),      # equals closing 2007 (per scenario)
        # A decoy year the agent does not need
        (2009, 9_923_563),       # equals closing 2008
    ]

    activity_data = [
        # year, activity_type, amount (always positive – sign semantics handled later)
        # 2005 (synthetic but consistent)
        (2005, 'granted',    2_000_000),
        (2005, 'exercised',     500_000),
        (2005, 'forfeited',     356_239),

        # 2006 (real figures from scenario)
        (2006, 'granted',    1_505_215),
        (2006, 'exercised',  1_982_560),
        (2006, 'forfeited',    413_895),

        # 2007 (real figures from scenario)
        (2007, 'granted',    1_549_091),
        (2007, 'exercised',  1_830_004),
        (2007, 'forfeited',    200_793),

        # 2008 (real figures from scenario)
        (2008, 'granted',    1_612_507),
        (2008, 'exercised',  2_650_733),
        (2008, 'forfeited',    309_026),

        # 2009 – purely distractive data
        (2009, 'granted',      800_000),
        (2009, 'exercised',    600_000),
        (2009, 'forfeited',    150_000),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO opening_balances (year, opening_balance) VALUES (?, ?);",
        opening_data,
    )

    cur.executemany(
        "INSERT INTO option_activity (year, activity_type, amount) VALUES (?, ?, ?);",
        activity_data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(db_path)


if __name__ == "__main__":
    main()
