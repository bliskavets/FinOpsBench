import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
#  Augmented synthetic DB generator  – **FIXED VERSION**
# -----------------------------------------------------------------------------
# Bug-fix explanation
# -------------------
# The previous iteration tried to INSERT into the column `usage_id`, but if the
# database file already existed (e.g. created by the *minimal* generator during
# earlier steps) the table `ipo_proceeds_usage` already existed **without** that
# column. Because the statement was guarded by `CREATE TABLE IF NOT EXISTS`, no
# new schema was created and the `executemany()` INSERT raised:
#     sqlite3.OperationalError: table ipo_proceeds_usage has no column named usage_id
#
# Solution
# --------
# 1)  **Always re-create** the three tables (`company`, `ipo`,
#     `ipo_proceeds_usage`) from scratch when this augmented generator runs.
# 2)  The simplest, most deterministic way is to DROP the tables if they exist
#     and then issue a fresh CREATE with the desired schema that *does* contain
#     the `usage_id` primary key.
#
# The numerical values and overall logic stay unchanged.
# -----------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"

###############################################################################
# Schema helpers
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:  # noqa: D401
    """Drop stale tables (if any) and create the augmented schema afresh."""
    cur = conn.cursor()

    # --------------------------------------------------------------
    #  Wipe previous schema that might have been created by the
    #  *minimal* generator or an older buggy run of this script.
    # --------------------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS ipo_proceeds_usage")
    cur.execute("DROP TABLE IF EXISTS ipo")
    cur.execute("DROP TABLE IF EXISTS company")

    # --------------------------------------------------------------
    #  Fresh schema (now includes `usage_id` in ipo_proceeds_usage)
    # --------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE company (
            company_id   INTEGER PRIMARY KEY,
            name         TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE ipo (
            ipo_id                INTEGER PRIMARY KEY,
            company_id            INTEGER NOT NULL,
            ipo_date              TEXT,                 -- ISO date
            net_proceeds_billions REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(company_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE ipo_proceeds_usage (
            usage_id        INTEGER PRIMARY KEY,
            ipo_id          INTEGER NOT NULL,
            description     TEXT NOT NULL,
            amount_billions REAL NOT NULL,             -- negative for outflow
            event_date      TEXT,
            FOREIGN KEY(ipo_id) REFERENCES ipo(ipo_id)
        )
        """
    )

    conn.commit()

###############################################################################
# Data population helpers
###############################################################################

def populate_data(conn: sqlite3.Connection) -> None:  # noqa: D401
    """Insert the augmented (Visa + distractor) dataset."""
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) Companies
    # ------------------------------------------------------------------
    companies = [
        (1, "Visa Inc."),
        (2, "Acme Technologies"),  # distractor
    ]
    cur.executemany("INSERT INTO company (company_id, name) VALUES (?, ?)", companies)

    # ------------------------------------------------------------------
    # 2) IPOs – one per company
    # ------------------------------------------------------------------
    ipos = [
        (1, 1, "2008-03-19", 19.1),  # Visa – target
        (2, 2, "2012-05-18", 16.0),  # Acme – noise
    ]
    cur.executemany(
        "INSERT INTO ipo (ipo_id, company_id, ipo_date, net_proceeds_billions) "
        "VALUES (?, ?, ?, ?)",
        ipos,
    )

    # ------------------------------------------------------------------
    # 3) Proceeds usage events (includes several distractors)
    # ------------------------------------------------------------------
    usage_rows = [
        # ---- Visa Inc. (ipo_id = 1) ----
        (1, 1, "Net IPO proceeds", 19.1, "2008-03-19"),
        (2, 1, "March 2008 redemptions of Class B & Class C (Series I) common stock", -13.4, "2008-03-31"),
        (3, 1, "Funding of escrow account", -3.0, "2008-03-31"),  # key row
        (4, 1, "Balance at September 30 2008", 2.7, "2008-09-30"),
        (5, 1, "October 2008 redemptions of Class C (Series II & III) common stock", -2.7, "2008-10-31"),
        (6, 1, "Balance of proceeds following October redemptions", 0.0, "2008-10-31"),
        (7, 1, "Miscellaneous advisory fees", -0.1, "2008-04-02"),  # noise

        # ---- Acme Technologies (ipo_id = 2) ----
        (8, 2, "Net IPO proceeds", 16.0, "2012-05-18"),
        (9, 2, "Underwriting fees", -0.8, "2012-05-18"),
        (10, 2, "Funding of escrow account", -2.0, "2012-05-18"),  # distractor – wrong company
        (11, 2, "General corporate purposes", -13.2, "2012-05-19"),
        (12, 2, "Remaining cash balance", 0.0, "2012-05-19"),
    ]

    cur.executemany(
        """
        INSERT INTO ipo_proceeds_usage (
            usage_id, ipo_id, description, amount_billions, event_date
        ) VALUES (?, ?, ?, ?, ?)
        """,
        usage_rows,
    )

    conn.commit()

###############################################################################
# Entry-point
###############################################################################

def main(db_path: str) -> None:  # noqa: D401
    """Generate (or overwrite) the augmented SQLite database."""

    # Ensure the parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    # For full reproducibility, *delete* any pre-existing DB file so we are sure
    # we start from a clean slate (alternative to DROP TABLES). This is safe in
    # the synthetic-env context but commented out to avoid surprises if the
    # caller expects an in-place update. Uncomment if desired.
    # ----------------------------------------------------------------------
    # if Path(db_path).exists():
    #     Path(db_path).unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic SQLite DB for the Visa IPO scenario (fixed version)"
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the augmented SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
