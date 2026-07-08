import argparse
import sqlite3
from pathlib import Path
import random


################################################################################
# Augmented synthetic database generator                                       #
#                                                                              #
# The augmented DB models a miniature multi-company financial dataset.          #
#                                                                              #
#   • Multiple companies (Adobe, Microsoft, Google)                            #
#   • Multiple fiscal years (2007-2011)                                        #
#   • Multiple line-items (Other Assets, Revenue, etc.)                        #
#   • A fact table "financials" that ties all three dimensions together.       #
#                                                                              #
# The correct answer for the benchmark question remains discoverable through   #
# Adobe's "Other Assets" figures for FY-2008 and FY-2009, which are inserted   #
# exactly as in the disclosure: 216,529 and 191,265 (thousands of USD).        #
# Other records are filled with random / decoy data to increase search space.  #
################################################################################


def create_db(db_path: Path):
    """Create an augmented SQLite database containing multi-company financial
    statement line-items. Only *some* of the data are relevant to the target
    question; the rest serve as distractors.
    """

    # Ensure parent directory exists & recreate the DB from scratch.
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Dimension tables -----------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE fiscal_years (
            fiscal_year  INTEGER PRIMARY KEY       -- e.g. 2008
        );

        CREATE TABLE line_items (
            line_item_id INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL      -- e.g. 'Other Assets'
        );
        """
    )

    # 2. Fact table -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financials (
            id            INTEGER PRIMARY KEY,
            company_id    INTEGER NOT NULL,
            line_item_id  INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            amount_thousands REAL NOT NULL,
            FOREIGN KEY(company_id)   REFERENCES companies(company_id),
            FOREIGN KEY(line_item_id) REFERENCES line_items(line_item_id),
            FOREIGN KEY(fiscal_year)  REFERENCES fiscal_years(fiscal_year)
        );
        """
    )

    # 3. Populate dimension tables -------------------------------------------
    companies = [
        (1, "Adobe Systems Incorporated"),
        (2, "Microsoft Corporation"),
        (3, "Alphabet Inc."),
    ]
    fiscal_years = [(year,) for year in range(2007, 2012)]
    line_items = [
        (1, "Other Assets"),
        (2, "Total Assets"),
        (3, "Revenue"),
        (4, "Net Income"),
        (5, "Cash and Cash Equivalents"),
    ]

    cur.executemany("INSERT INTO companies VALUES (?, ?)", companies)
    cur.executemany("INSERT INTO fiscal_years VALUES (?)", fiscal_years)
    cur.executemany("INSERT INTO line_items VALUES (?, ?)", line_items)

    # 4. Helper to generate pseudo-random financial data ----------------------
    rng = random.Random(42)  # deterministic for reproducibility

    def random_amount(base: int) -> float:
        """Return a pseudo-random amount around *base* (+/-20%)."""
        factor = rng.uniform(0.8, 1.2)
        return round(base * factor, 0)

    # 5. Insert decoy data for all companies/years/line-items -----------------
    #    We'll overwrite the specific Adobe / Other Assets figures afterwards
    financial_rows = []
    for company_id, _ in companies:
        for (line_item_id, _) in line_items:
            for (year,) in fiscal_years:
                # crude base mapping just to get different scales per line-item
                base_lookup = {
                    1: 200_000,  # Other Assets
                    2: 1_000_000,  # Total Assets
                    3: 5_000_000,  # Revenue
                    4: 1_000_000,  # Net Income
                    5: 500_000,  # Cash
                }
                base = base_lookup[line_item_id]
                amount = random_amount(base)
                financial_rows.append((company_id, line_item_id, year, amount))

    cur.executemany(
        "INSERT INTO financials (company_id, line_item_id, fiscal_year, amount_thousands) "
        "VALUES (?, ?, ?, ?)",
        financial_rows,
    )

    # 6. Overwrite Adobe "Other Assets" for 2008 & 2009 with authoritative data
    authoritative_data = {
        2008: 216_529,
        2009: 191_265,
    }
    for year, amount in authoritative_data.items():
        cur.execute(
            """
            UPDATE financials
               SET amount_thousands = ?
             WHERE company_id = 1               -- Adobe
               AND line_item_id = 1            -- Other Assets
               AND fiscal_year  = ?;
            """,
            (amount, year),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
