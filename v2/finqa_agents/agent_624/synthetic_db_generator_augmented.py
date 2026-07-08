import argparse
import sqlite3
import random
from pathlib import Path

"""
Augmented synthetic database generator for derivative instrument notional amounts.
Compared with the basic generator, this version introduces a richer schema and
extra (irrelevant) data to force multi-hop reasoning.

Schema overview
---------------
1. contract_types
   id INTEGER PRIMARY KEY
   name TEXT UNIQUE                  -- e.g. "interest rate contracts"
   risk_family TEXT                  -- e.g. "rate", "fx", "commodity", etc.

2. derivative_notional
   year INTEGER                      -- fiscal year (e.g. 2012)
   contract_type_id INTEGER          -- FK -> contract_types.id
   notional_millions REAL            -- notional amount in millions
   FOREIGN KEY(contract_type_id) REFERENCES contract_types(id)
   PRIMARY KEY(year, contract_type_id)

3. derivative_notional_quarter  (distractor table – not used by the correct plan)
   year INTEGER
   quarter INTEGER                   -- 1-4
   contract_type_id INTEGER
   notional_millions REAL

4. hedging_designations  (another distractor table)
   designation_id INTEGER PRIMARY KEY
   designation_name TEXT             -- e.g. "cash flow hedge"

5. contract_designations  (many-to-many mapping between contracts and designations)
   year INTEGER
   contract_type_id INTEGER
   designation_id INTEGER
   FOREIGN KEY(contract_type_id) REFERENCES contract_types(id)
   FOREIGN KEY(designation_id) REFERENCES hedging_designations(designation_id)
   PRIMARY KEY(year, contract_type_id, designation_id)

Only the first two tables are required to compute the target answer, but the
rest are added to increase the search space and the temptation for an agent to
explore dead ends.
"""

def create_schema(cur):
    cur.executescript(
        """
        DROP TABLE IF EXISTS contract_designations;
        DROP TABLE IF EXISTS derivative_notional_quarter;
        DROP TABLE IF EXISTS derivative_notional;
        DROP TABLE IF EXISTS hedging_designations;
        DROP TABLE IF EXISTS contract_types;
        
        CREATE TABLE contract_types (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            risk_family TEXT
        );

        CREATE TABLE derivative_notional (
            year INTEGER,
            contract_type_id INTEGER,
            notional_millions REAL,
            PRIMARY KEY (year, contract_type_id),
            FOREIGN KEY (contract_type_id) REFERENCES contract_types(id)
        );

        CREATE TABLE derivative_notional_quarter (
            year INTEGER,
            quarter INTEGER,
            contract_type_id INTEGER,
            notional_millions REAL,
            PRIMARY KEY (year, quarter, contract_type_id),
            FOREIGN KEY (contract_type_id) REFERENCES contract_types(id)
        );

        CREATE TABLE hedging_designations (
            designation_id INTEGER PRIMARY KEY,
            designation_name TEXT UNIQUE
        );

        CREATE TABLE contract_designations (
            year INTEGER,
            contract_type_id INTEGER,
            designation_id INTEGER,
            PRIMARY KEY (year, contract_type_id, designation_id),
            FOREIGN KEY (contract_type_id) REFERENCES contract_types(id),
            FOREIGN KEY (designation_id) REFERENCES hedging_designations(designation_id)
        );
        """
    )


def seed_contract_types(cur):
    contract_types = [
        (1, "foreign currency exchange contracts", "fx"),
        (2, "interest rate contracts", "rate"),
        (3, "commodity contracts", "commodity"),
        # extra distractor types
        (4, "equity option contracts", "equity"),
        (5, "credit default swaps", "credit"),
    ]
    cur.executemany("INSERT INTO contract_types (id, name, risk_family) VALUES (?,?,?)", contract_types)


def seed_derivative_notional(cur):
    random.seed(42)

    # Base truth data for 2012 and 2011 (these match the scenario numbers except we drop the explicit TOTAL row)
    truth_rows = {
        2012: {
            1: 570.0,   # foreign currency exchange contracts
            2: 2150.0,  # interest rate contracts
            3: 136.0,   # commodity contracts
            4: 400.0,   # equity option (irrelevant)
            5: 150.0,   # credit default swap (irrelevant)
        },
        2011: {
            1: 1265.0,
            2: 600.0,
            3: 175.0,
            4: 380.0,
            5: 140.0,
        },
    }

    rows = []

    # Generate years 2010-2013 for noise; 2012/2011 use truthful data defined above
    for year in range(2010, 2014):
        for ct_id in range(1, 6):
            if year in truth_rows:
                notional = truth_rows[year][ct_id]
            else:
                # fabricate random but plausible numbers (100-2500)
                notional = round(random.uniform(100, 2500), 1)
            rows.append((year, ct_id, notional))

    cur.executemany(
        "INSERT INTO derivative_notional (year, contract_type_id, notional_millions) VALUES (?,?,?)",
        rows,
    )

    # Seed the quarterly table with random splits just as a decoy
    quarter_rows = []
    for (year, ct_id, annual_notional) in rows:
        remaining = annual_notional
        for q in range(1, 4):
            # allocate random portion but leave some for Q4
            portion = round(random.uniform(0.15, 0.3) * annual_notional, 1)
            remaining -= portion
            quarter_rows.append((year, q, ct_id, portion))
        quarter_rows.append((year, 4, ct_id, round(remaining, 1)))
    cur.executemany(
        "INSERT INTO derivative_notional_quarter (year, quarter, contract_type_id, notional_millions) VALUES (?,?,?,?)",
        quarter_rows,
    )


def seed_hedging_tables(cur):
    designations = [
        (1, "cash flow hedge"),
        (2, "fair value hedge"),
        (3, "net investment hedge"),
        (4, "other"),
    ]
    cur.executemany("INSERT INTO hedging_designations (designation_id, designation_name) VALUES (?,?)", designations)

    # Randomly attach designations to contracts per year (pure noise)
    mapping_rows = []
    for year in range(2010, 2014):
        for ct_id in range(1, 6):
            # each contract type gets between 1-3 designations
            chosen = random.sample([1, 2, 3, 4], k=random.randint(1, 3))
            for d in chosen:
                mapping_rows.append((year, ct_id, d))
    cur.executemany(
        "INSERT INTO contract_designations (year, contract_type_id, designation_id) VALUES (?,?,?)",
        mapping_rows,
    )


def create_augmented_db(db_path: str):
    Path(db_path).unlink(missing_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    seed_contract_types(cur)
    seed_derivative_notional(cur)
    seed_hedging_tables(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be saved.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
