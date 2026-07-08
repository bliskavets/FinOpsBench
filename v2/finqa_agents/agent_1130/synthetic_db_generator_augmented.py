import argparse
import sqlite3
from random import uniform, choice, seed

"""
synthetic_db_generator_augmented.py
-----------------------------------
This **augmented** version of the database generator builds a richer schema
intended to make tool-based reasoning harder for an agent.  The core numbers
needed to answer the task (Mastercard's risk-free rates for 2008 & 2009)
are still present, but they are now embedded in a multi-table structure with
many confounding rows.

Schema (relational):

1. companies
   ├── company_id  INTEGER  PRIMARY KEY
   └── name        TEXT UNIQUE             (e.g. "Mastercard")

2. parameter_types
   ├── param_id    INTEGER  PRIMARY KEY
   └── name        TEXT UNIQUE             (e.g. "risk_free_rate")

3. option_assumption_values
   ├── company_id  INTEGER  FK → companies.company_id
   ├── fiscal_year INTEGER
   ├── param_id    INTEGER  FK → parameter_types.param_id
   ├── value       REAL                     (store percentages as 2.5 for 2.5 %)
   └── PRIMARY KEY (company_id, fiscal_year, param_id)

Design considerations for increased difficulty:
• Multiple companies (Visa, AmEx, Discover, etc.) and multiple years are
  populated so that an agent must *filter* for the correct company and years.
• Irrelevant parameters (volatility, dividend yield …) are mixed together in
  the same fact table.
• A couple of decoy parameter types share very similar names (e.g.
  "risk_free_rate_estimate") to tempt incorrect joins/look-ups.
"""


MASTER_CARD_RATES = {
    2007: 4.4,
    2008: 3.2,
    2009: 2.5,
}

OTHER_COMPANIES = [
    ("Visa"        , {2007: 4.5, 2008: 3.6, 2009: 2.8}),
    ("AmericanExpress", {2007: 4.3, 2008: 3.1, 2009: 2.6}),
    ("Discover"    , {2007: 4.6, 2008: 3.9, 2009: 3.0}),
]

PARAMETERS_CORE = [
    "risk_free_rate",
    "expected_term_years",
    "expected_volatility",
    "expected_dividend_yield",
]

# Extra decoy parameters for noise
PARAMETERS_DECOY = [
    "risk_free_rate_estimate",  # looks deceptively similar
    "model_confidence_score",
]

# Create deterministic random noise for the irrelevant parameters
seed(42)

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS option_assumption_values;
        DROP TABLE IF EXISTS parameter_types;
        DROP TABLE IF EXISTS companies;
        
        CREATE TABLE companies (
            company_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE parameter_types (
            param_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL
        );

        CREATE TABLE option_assumption_values (
            company_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            param_id    INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (company_id, fiscal_year, param_id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (param_id)   REFERENCES parameter_types(param_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate companies table
    # ------------------------------------------------------------------
    companies_to_insert = ["Mastercard"] + [c[0] for c in OTHER_COMPANIES]
    cur.executemany("INSERT INTO companies (name) VALUES (?);",
                    [(name,) for name in companies_to_insert])

    # Retrieve IDs for later inserts
    cur.execute("SELECT company_id, name FROM companies;")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate parameter_types table
    # ------------------------------------------------------------------
    all_parameters = PARAMETERS_CORE + PARAMETERS_DECOY
    cur.executemany("INSERT INTO parameter_types (name) VALUES (?);",
                    [(p,) for p in all_parameters])

    cur.execute("SELECT param_id, name FROM parameter_types;")
    param_id_map = {name: pid for pid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Helper to insert a single value row
    # ------------------------------------------------------------------
    def insert_value(company: str, year: int, param_name: str, val: float):
        cur.execute(
            """INSERT OR REPLACE INTO option_assumption_values
                   (company_id, fiscal_year, param_id, value)
                   VALUES (?, ?, ?, ?);""",
            (
                company_id_map[company],
                year,
                param_id_map[param_name],
                val,
            ),
        )

    # ------------------------------------------------------------------
    # Insert the TRUE signal rows for Mastercard
    # ------------------------------------------------------------------
    for yr, rate in MASTER_CARD_RATES.items():
        insert_value("Mastercard", yr, "risk_free_rate", rate)
        # Add other core parameters with random yet realistic numbers
        insert_value("Mastercard", yr, "expected_term_years", round(uniform(6.0, 6.5), 2))
        insert_value("Mastercard", yr, "expected_volatility", round(uniform(30.0, 45.0), 1))
        insert_value("Mastercard", yr, "expected_dividend_yield", round(uniform(0.3, 0.7), 1))
        # Decoy parameter having slightly different values
        insert_value("Mastercard", yr, "risk_free_rate_estimate", round(rate + uniform(-0.1, 0.1), 2))
        insert_value("Mastercard", yr, "model_confidence_score", round(uniform(0.7, 0.95), 2))

    # ------------------------------------------------------------------
    # Insert rows for OTHER companies to create noise
    # ------------------------------------------------------------------
    for comp_name, yearly_rates in OTHER_COMPANIES:
        for yr in [2006, 2007, 2008, 2009, 2010]:
            # Risk-free rate: use provided when available, else a random plausible one
            rate = yearly_rates.get(yr, round(uniform(2.0, 5.0), 1))
            insert_value(comp_name, yr, "risk_free_rate", rate)
            # Populate other parameters with random data/decoys
            for param in PARAMETERS_CORE[1:]:  # skip risk_free_rate (handled)
                insert_value(comp_name, yr, param, round(uniform(1.0, 80.0), 2))
            for param in PARAMETERS_DECOY:
                insert_value(comp_name, yr, param, round(uniform(0.0, 5.0), 2))

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()