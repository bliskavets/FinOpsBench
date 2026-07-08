import argparse
import sqlite3
import random

"""
This script creates a **richer and more fragmented** synthetic SQLite database that
still contains the factual information needed to answer the question:

    "What was the greatest annual amount in millions of cumulative foreign currency translation?"

Compared with the minimal database, the augmented version:
1. Splits information across three inter-related tables (`fiscal_years`,
   `oci_components`, `oci_amounts`).
2. Adds several *distractor* components and fiscal years that are **not** needed
   for answering the target question but increase the search space.
3. Inserts extra rows for the relevant component so that the agent must still
   identify the maximum value (which remains 70).

Schema
======

fiscal_years
------------
| year_id INTEGER PRIMARY KEY | year INTEGER UNIQUE NOT NULL |

oci_components
--------------
| component_id INTEGER PRIMARY KEY | name TEXT UNIQUE NOT NULL | description TEXT |

oci_amounts
-----------
| amount_id INTEGER PRIMARY KEY |
| year_id   INTEGER NOT NULL    |  -- FK to fiscal_years.year_id
| component_id INTEGER NOT NULL |  -- FK to oci_components.component_id
| amount_millions INTEGER NOT NULL |

Foreign keys are enforced.

Data inserted
=============
Years inserted: 2005-2010 inclusive.

Components inserted (subset shown):
    1. cumulative_foreign_currency_translation           (relevant)
    2. unrealized_losses_available_for_sale_securities  (distractor)
    3. unrealized_gains_derivative_instruments          (distractor)
    4. accumulated_other_comprehensive_income           (distractor)

Amounts for cumulative_foreign_currency_translation (in millions):
    2005 → 65   (distractor but < 70)
    2006 → 19
    2007 → 70   ← **maximum**
    2008 → 59
    2009 → 50
    2010 → 68   (close but still < 70)

All other component/year combinations receive random integers in a realistic
range (-150 … 150) to act as noise.
"""

# ------------------------------
# Helpers
# ------------------------------

def create_connection(db_path: str):
    # Enforce foreign keys
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables for idempotence
    cur.executescript(
        """
        DROP TABLE IF EXISTS oci_amounts;
        DROP TABLE IF EXISTS oci_components;
        DROP TABLE IF EXISTS fiscal_years;
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_years (
            year_id INTEGER PRIMARY KEY,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE oci_components (
            component_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE oci_amounts (
            amount_id INTEGER PRIMARY KEY,
            year_id INTEGER NOT NULL,
            component_id INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (year_id) REFERENCES fiscal_years(year_id),
            FOREIGN KEY (component_id) REFERENCES oci_components(component_id)
        );
        """
    )

    conn.commit()


def populate_static_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert fiscal years 2005-2010
    years = list(range(2005, 2011))
    cur.executemany(
        "INSERT INTO fiscal_years (year) VALUES (?);",
        [(y,) for y in years],
    )

    # Map of component name → description
    components = {
        "cumulative_foreign_currency_translation": "Cumulative translation adjustment for subsidiaries with non-USD functional currency.",
        "unrealized_losses_available_for_sale_securities": "Unrealized losses on AFS securities (net of tax).",
        "unrealized_gains_derivative_instruments": "Unrealized gains on cash-flow hedge derivatives.",
        "accumulated_other_comprehensive_income": "Aggregate OCI balance.",
    }
    cur.executemany(
        "INSERT INTO oci_components (name, description) VALUES (?, ?);",
        list(components.items()),
    )

    conn.commit()

    # Fetch IDs for reference
    cur.execute("SELECT year_id, year FROM fiscal_years;")
    year_id_map = {year: year_id for year_id, year in cur.fetchall()}

    cur.execute("SELECT component_id, name FROM oci_components;")
    comp_id_map = {name: comp_id for comp_id, name in cur.fetchall()}

    # Insert **true** amounts for the key component
    key_comp = "cumulative_foreign_currency_translation"
    key_data = {
        2005: 65,
        2006: 19,
        2007: 70,  # <- maximum value that should be returned by any correct solution
        2008: 59,
        2009: 50,
        2010: 68,
    }
    cur.executemany(
        "INSERT INTO oci_amounts (year_id, component_id, amount_millions) VALUES (?, ?, ?);",
        [
            (year_id_map[yr], comp_id_map[key_comp], amt)
            for yr, amt in key_data.items()
        ],
    )

    # Insert *noise* data for other components/years
    random.seed(42)
    noise_components = [
        "unrealized_losses_available_for_sale_securities",
        "unrealized_gains_derivative_instruments",
        "accumulated_other_comprehensive_income",
    ]
    for comp in noise_components:
        for yr in years:
            # Skip if accidental duplicate (we inserted only key component so far)
            amt = random.randint(-150, 150)
            cur.execute(
                "INSERT INTO oci_amounts (year_id, component_id, amount_millions) VALUES (?, ?, ?);",
                (year_id_map[yr], comp_id_map[comp], amt),
            )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database with multiple tables and distractors.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    create_schema(conn)
    populate_static_data(conn)
    conn.close()
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
