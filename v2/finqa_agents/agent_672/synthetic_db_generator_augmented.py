import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator.

The augmented schema introduces multiple related tables to make the data
retrieval path less direct:

1. companies              – one row per company that appears in the data set
2. benefit_plans          – benefit plans offered by each company
3. plan_contributions     – annual monetary contributions made to a plan,
                            split by contribution_type (e.g., MATCHING)

The information required to answer the benchmark question (the sum of 2016 and
2015 matching contributions to the 401(k) plan for SL Green Realty Corp.) is
still present, but it now sits two foreign-key hops away from the top-level
company row.  Additional noise rows are inserted to increase the search space
for an autonomous agent.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop existing objects to keep the generator idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS plan_contributions;
        DROP TABLE IF EXISTS benefit_plans;
        DROP TABLE IF EXISTS companies;
        """
    )

    # 1. Companies
    cur.execute(
        """
        CREATE TABLE companies (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL UNIQUE
        )
        """
    )

    # 2. Benefit plans (each belongs to a company)
    cur.execute(
        """
        CREATE TABLE benefit_plans (
            id          INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL,
            plan_type   TEXT NOT NULL,   -- e.g., 401k, PENSION
            plan_name   TEXT NOT NULL,
            currency    TEXT NOT NULL,   -- e.g., USD
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    # 3. Annual contributions to the plan
    cur.execute(
        """
        CREATE TABLE plan_contributions (
            id                  INTEGER PRIMARY KEY,
            plan_id             INTEGER NOT NULL,
            fiscal_year         INTEGER NOT NULL,
            contribution_type   TEXT NOT NULL,   -- MATCHING / NONMATCHING / OTHER
            amount              INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES benefit_plans(id)
        )
        """
    )

    conn.commit()


def populate_seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Companies
    # ------------------------------------------------------------------
    companies = [
        (1, "SL Green Realty Corp"),
        (2, "ACME Holdings"),
        (3, "Global Real Estate Partners"),
    ]
    cur.executemany("INSERT INTO companies(id, name) VALUES (?, ?)", companies)

    # ------------------------------------------------------------------
    # 2. Benefit plans
    # ------------------------------------------------------------------
    benefit_plans = [
        (1, 1, "401k", "SLG 401(k) Savings Plan", "USD"),
        (2, 1, "PENSION", "SLG Pension Plan", "USD"),
        (3, 2, "401k", "ACME 401(k) Retirement Plan", "USD"),
        (4, 3, "401k", "Global RE 401(k)", "USD"),
    ]
    cur.executemany(
        "INSERT INTO benefit_plans(id, company_id, plan_type, plan_name, currency) "
        "VALUES (?, ?, ?, ?, ?)",
        benefit_plans,
    )

    # ------------------------------------------------------------------
    # 3. Plan contributions
    #    • The *critical* rows (plan_id = 1, contribution_type = 'MATCHING',
    #      years 2015 & 2016) contain the values necessary to answer the
    #      benchmark question.
    #    • We also add 2017 for realism and a mix of noise rows for other plans
    #      and contribution types so that agents cannot trivially identify the
    #      target rows.
    # ------------------------------------------------------------------
    contributions = [
        # -----------  SL Green Realty Corp – 401(k) MATCHING  -------------
        (1, 1, 2015, "MATCHING", 550_000),
        (2, 1, 2016, "MATCHING", 566_000),
        (3, 1, 2017, "MATCHING", 728_782),
        # Non-matching contributions for SLG 401(k) – distractors
        (4, 1, 2016, "NONMATCHING", 120_000),
        (5, 1, 2015, "DISCRETIONARY", 95_500),
        # -----------  SL Green Realty Corp – Pension Plan  ----------------
        (6, 2, 2015, "EMPLOYER", 2_732_000),
        (7, 2, 2016, "EMPLOYER", 3_979_000),
        # -----------  ACME Holdings – 401(k) ------------------------------
        (8, 3, 2015, "MATCHING", 230_000),
        (9, 3, 2016, "MATCHING", 250_000),
        # -----------  Global Real Estate Partners – 401(k) ----------------
        (10, 4, 2015, "MATCHING", 410_000),
        (11, 4, 2016, "MATCHING", 435_000),
    ]
    cur.executemany(
        "INSERT INTO plan_contributions(id, plan_id, fiscal_year, contribution_type, amount) "
        "VALUES (?, ?, ?, ?, ?)",
        contributions,
    )

    conn.commit()


def main(db_path: Path) -> None:
    """Create (or recreate) the SQLite database at *db_path*."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database should be saved.",
    )
    args = parser.parse_args()

    main(Path(args.output))
