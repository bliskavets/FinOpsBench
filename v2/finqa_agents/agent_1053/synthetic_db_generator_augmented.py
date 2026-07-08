import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds an *augmented* version of the synthetic finance SQLite database.  
The schema is deliberately more complex than in the minimal database so that an agent
has to perform several hops of reasoning (for instance, summing quarterly figures)
to obtain the yearly "interest incurred" amounts.

Design highlights:
1. financial_year      – master table containing one row per fiscal year
2. interest_quarterly  – stores quarterly amounts for various interest components
      columns: (year_id, quarter, component, amount)
      component is one of:          "interest_incurred", "capitalized_interest"
                                   "interest_expense",  "other_interest" (noise)
3. interest_expense_yearly – holds pre-aggregated yearly totals for *interest_expense*
                             (included to create alternative – and wrong – data path)

We populate realistic data for 2013-2015 that *match* the scenario values once the
four quarters are summed. Additional distractor years (2012 & 2016) and extra
components are inserted to increase the search space.

After running, the caller will have a SQLite file containing the schema and data
at the location supplied via --output (default expected downstream is
"synthetic_finance.db").
"""

# -----------------------------
# Raw yearly figures (millions)
# -----------------------------
YEARS_TARGET = {
    2015: {
        "interest_incurred": 152.6,
        "capitalized_interest": 49.1,
        "interest_expense": 103.5,
    },
    2014: {
        "interest_incurred": 158.1,
        "capitalized_interest": 33.0,
        "interest_expense": 125.1,
    },
    2013: {
        "interest_incurred": 167.6,
        "capitalized_interest": 25.8,
        "interest_expense": 141.8,
    },
}

# Extra noisy years
YEARS_NOISE = {
    2016: {
        "interest_incurred": 149.3,
        "capitalized_interest": 50.7,
        "interest_expense": 98.6,
    },
    2012: {
        "interest_incurred": 170.0,   # higher than any target year – red herring
        "capitalized_interest": 20.0,
        "interest_expense": 150.0,
    },
}

# Merge for convenience
ALL_YEARS = {**YEARS_TARGET, **YEARS_NOISE}

# --------------------------------------------------------
# Helper to split yearly totals equally across four quarters
# --------------------------------------------------------

def split_equally(amount: float):
    """Return list [q1, q2, q3, q4] each being a rounded share of *amount*."""
    quarter_val = round(amount / 4.0, 2)
    # Make last quarter absorb any rounding difference
    q = [quarter_val] * 4
    q[-1] = round(amount - (quarter_val * 3), 2)
    return q


# ----------------
# Build the schema
# ----------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop existing objects for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS interest_expense_yearly;
        DROP TABLE IF EXISTS interest_quarterly;
        DROP TABLE IF EXISTS financial_year;
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_year (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE interest_quarterly (
            year_id INTEGER NOT NULL,
            quarter INTEGER CHECK(quarter BETWEEN 1 AND 4),
            component TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(year_id) REFERENCES financial_year(year_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE interest_expense_yearly (
            year_id INTEGER PRIMARY KEY,
            total_amount REAL NOT NULL,
            FOREIGN KEY(year_id) REFERENCES financial_year(year_id)
        );
        """
    )

    conn.commit()


# ----------------------------
# Populate with synthetic data
# ----------------------------

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert years and capture generated IDs
    year_id_map = {}
    for yr in sorted(ALL_YEARS.keys()):
        cur.execute("INSERT INTO financial_year (fiscal_year) VALUES (?)", (yr,))
        year_id_map[yr] = cur.lastrowid

    # Insert quarterly rows for each interest component
    for yr, comps in ALL_YEARS.items():
        yid = year_id_map[yr]
        for component, yearly_total in comps.items():
            quarters = split_equally(yearly_total)
            for q_num, q_amt in enumerate(quarters, start=1):
                cur.execute(
                    "INSERT INTO interest_quarterly (year_id, quarter, component, amount) VALUES (?, ?, ?, ?)",
                    (yid, q_num, component, q_amt),
                )

        # Also insert redundant yearly total for *interest_expense* only (noise table)
        cur.execute(
            "INSERT INTO interest_expense_yearly (year_id, total_amount) VALUES (?, ?)",
            (yid, comps["interest_expense"]),
        )

    conn.commit()


# --------------
# Main execution
# --------------

def build_database(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (quarterly granularity)")
    parser.add_argument("--output", required=True, help="Path to write SQLite database, e.g. synthetic_finance.db")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
