import argparse
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic (augmented) finance DB generator
# ---------------------------------------------------------------------------
# This script intentionally builds a more intricate schema than the minimal
# version so that agents need to reason through several tables / joins to
# recover the same core facts (Visa option-pricing numbers for 2015 & 2016).
# ---------------------------------------------------------------------------

def _create_tables(cur: sqlite3.Cursor):
    """Create all tables needed for the augmented environment."""

    # Drop beforehand to keep the script idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS metric_annotations;
        DROP TABLE IF EXISTS option_pricing;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Core dimension tables
    cur.execute(
        """
        CREATE TABLE companies (
            company_id     INTEGER PRIMARY KEY,
            company_name   TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE years (
            year_id        INTEGER PRIMARY KEY,
            fiscal_year    INTEGER NOT NULL UNIQUE
        );
        """
    )

    # Fact table with the actual fair-value numbers.
    cur.execute(
        """
        CREATE TABLE option_pricing (
            pricing_id              INTEGER PRIMARY KEY,
            company_id              INTEGER NOT NULL,
            year_id                 INTEGER NOT NULL,
            fair_value_per_option   REAL    NOT NULL,

            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (year_id)    REFERENCES years(year_id)
        );
        """
    )

    # Extra table solely for distraction purposes – not needed for the answer.
    cur.execute(
        """
        CREATE TABLE metric_annotations (
            annotation_id   INTEGER PRIMARY KEY,
            pricing_id      INTEGER,
            note_type       TEXT,
            note_text       TEXT,
            FOREIGN KEY (pricing_id) REFERENCES option_pricing(pricing_id)
        );
        """
    )


def _seed_dimension_tables(cur: sqlite3.Cursor):
    """Insert companies and years."""
    companies = [
        (1, "Visa Inc."),
        (2, "MasterCard"),
        (3, "American Express"),
    ]
    cur.executemany("INSERT INTO companies (company_id, company_name) VALUES (?, ?);", companies)

    years = [
        (1, 2014),
        (2, 2015),
        (3, 2016),
        (4, 2017),  # distractor year
    ]
    cur.executemany("INSERT INTO years (year_id, fiscal_year) VALUES (?, ?);", years)


def _seed_option_pricing(cur: sqlite3.Cursor):
    """Insert fair-value option pricing numbers for several companies / years."""
    # Mapping helpers for readability
    company = {
        "Visa": 1,
        "MasterCard": 2,
        "AmEx": 3,
    }
    year = {
        2014: 1,
        2015: 2,
        2016: 3,
        2017: 4,
    }

    rows: List[Tuple[int, int, float]] = [
        # Visa — the only company relevant to the final answer.
        (company["Visa"], year[2014], 11.03),
        (company["Visa"], year[2015], 12.04),
        (company["Visa"], year[2016], 15.01),
        (company["Visa"], year[2017], 15.55),  # stray number (distractor)

        # Other companies – pure distractors.
        (company["MasterCard"], year[2014], 9.87),
        (company["MasterCard"], year[2015], 10.45),
        (company["MasterCard"], year[2016], 11.02),

        (company["AmEx"], year[2015], 11.77),
        (company["AmEx"], year[2016], 13.12),
    ]

    cur.executemany(
        """
        INSERT INTO option_pricing (company_id, year_id, fair_value_per_option)
        VALUES (?, ?, ?);
        """,
        rows,
    )


def _seed_annotations(cur: sqlite3.Cursor):
    """Insert some meaningless annotations to further clutter the DB."""
    # Each annotation references an existing pricing_id (chosen lazily).
    cur.execute("SELECT pricing_id FROM option_pricing;")
    pricing_ids = [row[0] for row in cur.fetchall()]

    annotations = [
        (pid, "methodology", "Black-Scholes inputs verified.") for pid in pricing_ids[:3]
    ] + [
        (pid, "review", "Audit completed, no issues found.") for pid in pricing_ids[3:6]
    ]

    cur.executemany(
        """
        INSERT INTO metric_annotations (pricing_id, note_type, note_text)
        VALUES (?, ?, ?);
        """,
        annotations,
    )


def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_tables(cur)
    _seed_dimension_tables(cur)
    _seed_option_pricing(cur)
    _seed_annotations(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB (harder version).")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
