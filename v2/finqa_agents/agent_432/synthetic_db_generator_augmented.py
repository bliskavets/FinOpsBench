import argparse
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
==================================

This **augmented** version of the database generator greatly expands the
simple schema that was used in the base environment.  The goal is to increase
relational complexity so that an agent must perform multi-hop reasoning to
reconstruct the numbers needed to answer the question, while still keeping the
true path _reachable_.

Key design choices that add difficulty:
1.  A **normalised** obligations table (one row per category / year / company)
    replaces the denormalised wide table.  The 2019 "total" figure is
    therefore *not* stored – it can only be obtained by **summing** all
    2019-category rows for the focal company.
2.  We introduce a **companies** dimension and populate the database with an
    additional, irrelevant company whose data may confuse less careful
    agents.
3.  The private-equity commitment has been split into _total_ and _funded_ so
    that the outstanding amount must be **derived**, not looked-up
    directly.  A second dummy company receives its own commitment record as a
    potential decoy.
4.  Extra, task-irrelevant tables and rows are created (e.g. commitment
    schedules) to enlarge the search space.

Despite these complications, the correct answer (1,065) remains obtainable by:
    • summing all 2019 contractual-obligation rows for **Acme Corp** (1,023)
    • computing the remaining PE commitment (120 – 78 = 42)
    • adding the two figures together (1,065)
"""

###########################################################################
#                                SCHEMAS                                  #
###########################################################################

COMPANIES_SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
    id   INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL
);
"""

OBLIGATIONS_SCHEMA = """
CREATE TABLE IF NOT EXISTS obligations (
    id         INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    category   TEXT NOT NULL,
    year       INTEGER NOT NULL,
    amount     INTEGER NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(id)
);
"""

PE_COMMITMENTS_SCHEMA = """
CREATE TABLE IF NOT EXISTS pe_commitments (
    company_id        INTEGER PRIMARY KEY,
    total_commitment  INTEGER NOT NULL,
    funded_to_date    INTEGER NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(id)
);
"""

# 100 % decorative for this task – included solely to enlarge the DB.
PE_COMMITMENT_SCHEDULE_SCHEMA = """
CREATE TABLE IF NOT EXISTS pe_commitment_schedule (
    id            INTEGER PRIMARY KEY,
    company_id    INTEGER NOT NULL,
    planned_year  INTEGER NOT NULL,
    planned_amt   INTEGER NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(id)
);
"""

###########################################################################
#                           DATA GENERATION                               #
###########################################################################

def seed_companies(cur):
    companies = [
        (1, "Acme Corp"),   # the company from the scenario
        (2, "Beta Holdings") # an irrelevant distractor company
    ]
    cur.executemany("INSERT OR IGNORE INTO companies (id, name) VALUES (?, ?);", companies)


def seed_obligations(cur):
    """Populate contractual obligations for two companies across multiple years."""
    acme_2019: List[Tuple[int, str, int]] = [
        (1, "long_term_debt_incl_interest", 508),
        (1, "operating_leases",              167),
        (1, "data_acquisition",              289),
        (1, "purchase_obligations",           17),
        (1, "benefit_obligations",            25),
        (1, "uncertain_income_tax_positions", 17),
    ]

    # Random, irrelevant data for other years and for a second company to act
    # as noise.
    years = [2020, 2021, 2022, 2023]
    categories_noise = [
        "long_term_debt_incl_interest",
        "operating_leases",
        "data_acquisition",
        "purchase_obligations",
        "benefit_obligations",
        "uncertain_income_tax_positions",
        "miscellaneous_services",
    ]

    noise_rows: List[Tuple[int, str, int]] = []
    for comp_id in [1, 2]:
        for yr in years:
            for cat in categories_noise:
                noise_rows.append((comp_id, cat, yr, random.randint(10, 3000)))

    # Transform acme_2019 into the 4-tuple format expected by the INSERT.
    acme_rows = [(comp_id, cat, 2019, amt) for (comp_id, cat, amt) in acme_2019]

    full_dataset = acme_rows + noise_rows
    cur.executemany(
        "INSERT INTO obligations (company_id, category, year, amount) VALUES (?, ?, ?, ?);",
        full_dataset,
    )


def seed_pe_commitments(cur):
    # (company_id, total_commitment, funded_to_date)
    records = [
        (1, 120, 78),  # Acme Corp – the only row relevant to the answer
        (2,  50, 40),  # Beta Holdings – distractor
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO pe_commitments (company_id, total_commitment, funded_to_date) VALUES (?, ?, ?);",
        records,
    )

    # Decorative scheduled cash-flow table – the agent should *not* need it.
    sched_rows = [
        # (company_id, planned_year, planned_amt)
        (1, 2020, 15),
        (1, 2021, 12),
        (1, 2022,  9),
        (2, 2019, 20),
        (2, 2020, 15),
    ]
    cur.executemany(
        "INSERT INTO pe_commitment_schedule (company_id, planned_year, planned_amt) VALUES (?, ?, ?);",
        sched_rows,
    )

###########################################################################
#                                 MAIN                                    #
###########################################################################

def main(output_path: str = "synthetic_finance.db"):
    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(
        COMPANIES_SCHEMA + OBLIGATIONS_SCHEMA + PE_COMMITMENTS_SCHEMA + PE_COMMITMENT_SCHEDULE_SCHEMA
    )

    # Populate data
    seed_companies(cur)
    seed_obligations(cur)
    seed_pe_commitments(cur)

    conn.commit()
    conn.close()
    print(f"Augmented synthetic database created at: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be stored.",
    )
    args = parser.parse_args()
    main(args.output)
