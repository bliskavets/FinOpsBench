import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator
=====================================
This generator produces a richer schema than the minimal one used in the
first part of the environment.  In addition to the core data that is
necessary to answer the target question (the *beginning allowance
balances*), it introduces a handful of extra tables and records that are
not directly relevant.  The primary goal is to lengthen the reasoning
path and create potential distractions for an autonomous agent.

Schema overview
---------------
1. fiscal_year
     id INTEGER PRIMARY KEY
     year TEXT UNIQUE            -- e.g. "2006"
     closing_date TEXT           -- ISO date of fiscal year‐end (noise)

2. allowance_metric
     id INTEGER PRIMARY KEY
     fiscal_year_id INTEGER NOT NULL  -- FK → fiscal_year(id)
     metric TEXT NOT NULL             -- "beginning_balance", ...
     amount INTEGER NOT NULL          -- amount in millions
     FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)

3. vendor_receivables   (irrelevant to the final answer)
4. derivative_contracts (irrelevant)

Only the first two tables are required to solve the task; the rest exist
solely to increase complexity and potential false leads.
"""

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def drop_tables(cur):
    tables = [
        "allowance_metric",
        "fiscal_year",
        "vendor_receivables",
        "derivative_contracts",
    ]
    for tbl in tables:
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")


def create_schema(cur):
    # Core tables --------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fiscal_year (
            id INTEGER PRIMARY KEY,
            year TEXT UNIQUE NOT NULL,
            closing_date TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE allowance_metric (
            id INTEGER PRIMARY KEY,
            fiscal_year_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount INTEGER NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
        )
        """
    )

    # Distraction tables -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE vendor_receivables (
            id INTEGER PRIMARY KEY,
            vendor_name TEXT,
            amount_millions REAL,
            fiscal_year_id INTEGER,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE derivative_contracts (
            id INTEGER PRIMARY KEY,
            contract_type TEXT,
            notional_millions REAL,
            gain_loss_millions REAL,
            fiscal_year_id INTEGER,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
        )
        """
    )


def populate_core_data(cur):
    # Insert fiscal years ------------------------------------------------------
    years = [
        ("2006", "2006-09-30"),
        ("2005", "2005-09-24"),
        ("2004", "2004-09-25"),
        # Noise fiscal years with smaller beginning balances
        ("2007", "2007-09-29"),
        ("2003", "2003-09-27"),
    ]

    cur.executemany(
        "INSERT INTO fiscal_year (year, closing_date) VALUES (?, ?)", years
    )

    # Fetch generated IDs so we can link allowance metrics
    cur.execute("SELECT id, year FROM fiscal_year")
    id_lookup = {row[1]: row[0] for row in cur.fetchall()}

    # Allowance metrics (amounts in millions) ----------------------------------
    metrics_data = [
        # year, metric, amount
        ("2006", "beginning_balance", 46),
        ("2006", "charged_to_costs", 17),
        ("2006", "deductions", -11),
        ("2006", "ending_balance", 52),

        ("2005", "beginning_balance", 47),
        ("2005", "charged_to_costs", 8),
        ("2005", "deductions", -9),
        ("2005", "ending_balance", 46),

        ("2004", "beginning_balance", 49),  # Highest beginning balance
        ("2004", "charged_to_costs", 3),
        ("2004", "deductions", -5),
        ("2004", "ending_balance", 47),

        # Noise years – smaller beginning balances so answer does not change
        ("2007", "beginning_balance", 40),
        ("2007", "charged_to_costs", 18),
        ("2007", "deductions", -12),
        ("2007", "ending_balance", 46),

        ("2003", "beginning_balance", 30),
        ("2003", "charged_to_costs", 4),
        ("2003", "deductions", -2),
        ("2003", "ending_balance", 32),
    ]

    allowance_rows = [
        (id_lookup[yr], metric, amt) for (yr, metric, amt) in metrics_data
    ]

    cur.executemany(
        "INSERT INTO allowance_metric (fiscal_year_id, metric, amount) VALUES (?, ?, ?)",
        allowance_rows,
    )


def populate_distraction_data(cur):
    # Populate vendor_receivables with numbers that look attractive but are irrelevant
    cur.execute("SELECT id FROM fiscal_year WHERE year='2006'")
    fy2006_id = cur.fetchone()[0]
    vendor_rows = [
        ("GlobalCircuit Inc.", 1600, fy2006_id),  # taken from scenario narrative
        ("Alpha Plastics", 250, fy2006_id),
    ]
    cur.executemany(
        "INSERT INTO vendor_receivables (vendor_name, amount_millions, fiscal_year_id) VALUES (?, ?, ?)",
        vendor_rows,
    )

    # Populate derivative contracts – more distractions
    cur.execute("SELECT id FROM fiscal_year WHERE year='2005'")
    fy2005_id = cur.fetchone()[0]
    derivative_rows = [
        ("FX Forward", 500, -3, fy2005_id),
        ("Interest Rate Swap", 200, 1.2, fy2005_id),
    ]
    cur.executemany(
        "INSERT INTO derivative_contracts (contract_type, notional_millions, gain_loss_millions, fiscal_year_id) VALUES (?, ?, ?, ?)",
        derivative_rows,
    )


# -----------------------------------------------------------------------------
# Entry point
# -----------------------------------------------------------------------------

def create_augmented_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    drop_tables(cur)
    create_schema(cur)
    populate_core_data(cur)
    populate_distraction_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for the allowance question"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_database(output_path)
