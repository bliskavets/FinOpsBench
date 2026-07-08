import argparse
import os
import sqlite3
from datetime import date


def create_augmented_database(db_path: str):
    """Create a more complex SQLite database that ultimately still contains
    the information required to compute the percentage of dilutive
    share-based plan equivalents for FY-2014, but scatters that information
    across multiple tables and adds a fair amount of distracting, irrelevant
    data.
    """

    # Reset any pre-existing DB for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1️⃣  Lookup / metadata tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            year_id      INTEGER PRIMARY KEY,
            year_label   TEXT    NOT NULL,
            year_end_dt  TEXT    NOT NULL,
            notes        TEXT
        );
        """
    )

    fiscal_year_rows = [
        (2016, "FY-2016", date(2016, 9, 30).isoformat(), "Regular 52-week fiscal period"),
        (2015, "FY-2015", date(2015, 9, 30).isoformat(), "Includes CareFusion acquisition"),
        (2014, "FY-2014", date(2014, 9, 30).isoformat(), "Baseline for dilution question"),
        # Add a couple of extra years to increase noise
        (2013, "FY-2013", date(2013, 9, 30).isoformat(), "Prior period comparative")
    ]
    cur.executemany(
        "INSERT INTO fiscal_years(year_id, year_label, year_end_dt, notes) VALUES(?,?,?,?);",
        fiscal_year_rows,
    )

    # ------------------------------------------------------------------
    # 2️⃣  Core metrics stored in an EAV-style table to force joins/filters
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE share_metrics (
            year_id      INTEGER NOT NULL,
            metric_code  TEXT    NOT NULL,   -- e.g. AVG_BASIC, AVG_DILUTED
            metric_value INTEGER NOT NULL,   -- stored *in thousands*
            PRIMARY KEY(year_id, metric_code),
            FOREIGN KEY(year_id) REFERENCES fiscal_years(year_id)
        );
        """
    )

    share_metric_rows = [
        # FY-2016
        (2016, "AVG_BASIC", 212_702),
        (2016, "AVG_DILUTED", 217_536),
        # FY-2015
        (2015, "AVG_BASIC", 202_537),
        (2015, "AVG_DILUTED", 207_509),
        # FY-2014  — the crucial figure we need is AVG_DILUTED = 197_709
        (2014, "AVG_BASIC", 193_299),
        (2014, "AVG_DILUTED", 197_709),
        # FY-2013  (noise)
        (2013, "AVG_BASIC", 190_100),
        (2013, "AVG_DILUTED", 194_850),
    ]
    cur.executemany(
        "INSERT INTO share_metrics(year_id, metric_code, metric_value) VALUES(?,?,?);",
        share_metric_rows,
    )

    # ------------------------------------------------------------------
    # 3️⃣  Dilutive equivalents by source — the numerator lives here
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE dilutive_equivalent_sources (
            year_id     INTEGER NOT NULL,
            source_code TEXT    NOT NULL,  -- e.g. SBP (share-based plans), CONVERT, ETC
            equiv_value INTEGER NOT NULL,  -- in thousands
            PRIMARY KEY(year_id, source_code),
            FOREIGN KEY(year_id) REFERENCES fiscal_years(year_id)
        );
        """
    )

    dilutive_rows = [
        # FY-2016
        (2016, "SBP", 4_834),
        (2016, "CONVERTIBLE_NOTES", 1_200),
        # FY-2015
        (2015, "SBP", 4_972),
        (2015, "CONVERTIBLE_NOTES", 1_150),
        # FY-2014  — critical value = 4_410
        (2014, "SBP", 4_410),
        (2014, "CONVERTIBLE_NOTES", 980),
        # FY-2013 (noise)
        (2013, "SBP", 4_250),
        (2013, "CONVERTIBLE_NOTES", 900),
    ]
    cur.executemany(
        "INSERT INTO dilutive_equivalent_sources(year_id, source_code, equiv_value) VALUES(?,?,?);",
        dilutive_rows,
    )

    # ------------------------------------------------------------------
    # 4️⃣  Irrelevant / decoy tables to mislead naïve agents
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE misc_financials (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id     INTEGER,
            item        TEXT,
            value       REAL,
            comment     TEXT,
            FOREIGN KEY(year_id) REFERENCES fiscal_years(year_id)
        );
        """
    )

    misc_rows = [
        (2016, "SG&A_EXPENSE", 1_200.5, "In millions"),
        (2015, "R&D_EXPENSE", 840.0, "In millions"),
        (2014, "ASR_CASH_OUTFLOW", 220.0, "Accelerated share repurchase"),
        (2013, "CAPEX", 500.3, "Capital expenditure"),
    ]
    cur.executemany(
        "INSERT INTO misc_financials(year_id, item, value, comment) VALUES(?,?,?,?);",
        misc_rows,
    )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------
# Entry-point CLI helpers
# ----------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with multi-table schema.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
