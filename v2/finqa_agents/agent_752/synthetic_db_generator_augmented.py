import sqlite3
import argparse
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# A richer version of the initial database. Instead of one aggregated figure
# per category/year we store multiple component rows.  The agent therefore has
# to (i) discover the right cash-flow categories, (ii) fetch all component rows
# for each category and (iii) aggregate them in order to compute the net change
# in cash for a given year.
# -----------------------------------------------------------------------------

CATEGORIES = [
    (1, "Operating"),
    (2, "Investing"),
    (3, "Financing"),
    (4, "FX")  # deliberately irrelevant for the question
]

# Helper structure:  year  → list[(category_id, sub_type, amount)]
DETAIL_DATA = {
    2016: [
        # Operating split into quarterly buckets (all positive because it is
        # "cash provided by operating activities").
        (1, "Q1", 450.0),
        (1, "Q2", 460.0),
        (1, "Q3", 470.0),
        (1, "Q4", 467.8),  #  ▶  1847.8 total

        # Investing split into three illustrative buckets.
        (2, "CapEx",      -600.0),
        (2, "Acquisition", -400.0),
        (2, "Asset sales",  38.8),  #  ▶  -961.2 total

        # Financing split into illustrative sub-types (mixture of in- and out-flows)
        (3, "Debt issuance",   200.0),
        (3, "Debt repayment", -700.0),
        (3, "Dividends",     -351.2),  #  ▶  -851.2 total

        # Exchange-rate effects – noise, not part of classic cash-flow sections
        (4, "FX translation", 5.0),
    ],
    # We also populate 2015 and 2014 with plausible but irrelevant numbers so
    # that the DB looks more realistic and forces the agent to filter by year.
    2015: [
        (1, "Q1", 415.0), (1, "Q2", 420.0), (1, "Q3", 410.0), (1, "Q4", 434.7),
        (2, "CapEx", -800.0), (2, "Acquisition", -700.0), (2, "Asset sales", 17.2),
        (3, "Debt issuance", 600.0), (3, "Debt repayment", -687.0), (3, "Dividends", -152.7),
        (4, "FX translation", -2.0),
    ],
    2014: [
        (1, "Q1", 375.0), (1, "Q2", 380.0), (1, "Q3", 390.0), (1, "Q4", 384.8),
        (2, "CapEx", -500.0), (2, "Acquisition", -500.0), (2, "Asset sales", 40.2),
        (3, "Debt issuance", 250.0), (3, "Debt repayment", -700.0), (3, "Dividends", -258.1),
        (4, "FX translation", 1.0),
    ],
}

# Optional: store a few completely unrelated data points that may mislead an
# uninformed agent.
OTHER_DATA = {
    2016: {"income_tax_paid": 265.0, "cash_interest_paid": 330.2},
    2015: {"income_tax_paid": 321.0, "cash_interest_paid": 327.6},
    2014: {"income_tax_paid": 280.0, "cash_interest_paid": 300.1},
}


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Category look-up table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id      INTEGER PRIMARY KEY,
            name    TEXT NOT NULL UNIQUE
        );
        """
    )

    # Cash-flow details table – one row per component/sub-type.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_details (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            sub_type     TEXT    NOT NULL,
            amount       REAL    NOT NULL,
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );
        """
    )

    # Misc table – purely distractive with values not required for the answer.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS miscellaneous_payments (
            year      INTEGER PRIMARY KEY,
            income_tax_paid       REAL,
            cash_interest_paid    REAL
        );
        """
    )

    conn.commit()


def populate(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert categories
    cur.executemany("INSERT OR IGNORE INTO categories(id, name) VALUES (?, ?);", CATEGORIES)

    # Insert cash-flow detail rows
    for yr, rows in DETAIL_DATA.items():
        cur.executemany(
            "INSERT INTO cash_flow_details(year, category_id, sub_type, amount) VALUES (?, ?, ?, ?);",
            [(yr, cid, stype, amt) for (cid, stype, amt) in rows],
        )

    # Insert misc / distracting data
    for yr, misc in OTHER_DATA.items():
        cur.execute(
            "INSERT OR REPLACE INTO miscellaneous_payments(year, income_tax_paid, cash_interest_paid) VALUES (?, ?, ?);",
            (yr, misc["income_tax_paid"], misc["cash_interest_paid"]),
        )

    conn.commit()


def main(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("synthetic_finance.db"))
    args = parser.parse_args()

    args.output.parent.mkdir(exist_ok=True, parents=True)
    main(args.output)
