import argparse
import os
import sqlite3
import random

############################################################
# Helper functions
############################################################

def create_tables(cur):
    """Create a richer schema that stores quarterly numbers for multiple
    companies and multiple financial categories.  The answer to the target
    question will be derivable by *aggregating* the quarterly rows for the
    category `Interest Expense` of company `Schlumberger`.  Additional noise
    rows are inserted for other companies / categories to increase the search
    space.
    """

    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_categories (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE quarterly_financials (
            company_id INTEGER,
            category_id INTEGER,
            year INTEGER,
            quarter TEXT,                    -- "Q1", "Q2", "Q3", "Q4"
            amount_million REAL,
            FOREIGN KEY(company_id) REFERENCES companies(id),
            FOREIGN KEY(category_id) REFERENCES financial_categories(id)
        );
        """
    )


def seed_reference_data(cur):
    """Insert the reference dimensions (companies & categories)."""
    companies = [
        (1, "Schlumberger"),
        (2, "Halliburton"),
        (3, "Baker Hughes"),
        (4, "Weatherford")
    ]
    cur.executemany("INSERT INTO companies (id, name) VALUES (?, ?);", companies)

    categories = [
        (1, "Interest Expense"),
        (2, "Revenue"),
        (3, "Research & Development"),
        (4, "General & Administrative")
    ]
    cur.executemany("INSERT INTO financial_categories (id, name) VALUES (?, ?);", categories)


def insert_noise_quarterly_rows(cur, company_id, category_id, year):
    """Insert random quarterly figures that are *not* relevant for the target
    path (noise only)."""
    for q in ("Q1", "Q2", "Q3", "Q4"):
        amount = random.randint(50, 800)  # arbitrary noise numbers
        cur.execute(
            """
            INSERT INTO quarterly_financials (company_id, category_id, year, quarter, amount_million)
            VALUES (?, ?, ?, ?, ?);
            """,
            (company_id, category_id, year, q, amount),
        )


def seed_quarterly_financials(cur):
    """Populate both the *true* rows and a healthy amount of distractor rows."""

    # ------------------------ TRUE DATA -------------------------------------
    schlumb_id = 1
    interest_cat_id = 1

    # Mapping year -> list of 4 quarterly figures that sum to the official
    # annual figures from the scenario.
    schlumberger_interest = {
        2010: [50, 52, 50, 55],   # sums to 207
        2011: [70, 75, 75, 78],   # sums to 298
    }

    for year, quarters in schlumberger_interest.items():
        for q_idx, amount in enumerate(quarters, start=1):
            quarter_name = f"Q{q_idx}"
            cur.execute(
                """
                INSERT INTO quarterly_financials (company_id, category_id, year, quarter, amount_million)
                VALUES (?, ?, ?, ?, ?);
                """,
                (schlumb_id, interest_cat_id, year, quarter_name, amount),
            )

    # ---------------------- DISTRACTOR DATA ---------------------------------
    # Add random data for other companies & categories across 2009-2012.
    other_company_ids = [2, 3, 4]
    all_category_ids = [1, 2, 3, 4]
    for comp_id in other_company_ids:
        for cat_id in all_category_ids:
            for yr in range(2009, 2013):
                insert_noise_quarterly_rows(cur, comp_id, cat_id, yr)

    # Also insert other categories for Schlumberger itself (noise)
    for cat_id in [2, 3, 4]:
        for yr in range(2009, 2013):
            insert_noise_quarterly_rows(cur, schlumb_id, cat_id, yr)


def create_augmented_database(db_path: str):
    """Create the augmented synthetic database with richer, more distracting
    structure while still containing the ground-truth numbers needed to answer
    the question.
    """
    # If a previous DB exists, wipe it so we start from scratch.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    seed_reference_data(cur)
    seed_quarterly_financials(cur)

    conn.commit()
    conn.close()


############################################################
# Entry-point
############################################################


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB with extra complexity.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
