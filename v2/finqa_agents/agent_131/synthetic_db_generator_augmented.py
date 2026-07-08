import argparse
import sqlite3
from pathlib import Path
import random

"""
This *augmented* database generator builds a richer schema than the minimal
version used previously.  Instead of a single table, we model a small portion
of a consolidated statement of cash-flows.  The extra indirection (statement
→ line items) – plus the presence of many superfluous rows – makes the path to
retrieve the needed numbers longer and therefore the environment harder.

Schema overview
---------------
1. cash_flow_statements
   id          INTEGER PRIMARY KEY
   year        INTEGER UNIQUE           -- fiscal year (e.g. 2007)
   currency    TEXT                     -- "USD" for all rows in our case

2. financing_line_items
   id              INTEGER PRIMARY KEY
   statement_id    INTEGER  REFERENCES cash_flow_statements(id)
   line_item_name  TEXT                -- e.g. "net_cash_used_in_financing_activities"
   amount          REAL                -- signed number, in millions USD

NOTE: We deliberately add MANY extra line-items that are *not* required for the
question so that an agent has to identify the correct one.
"""

# ---------------------------------------------------------------------------
# Helper data – values taken from the original table excerpt in the scenario.
# ---------------------------------------------------------------------------
CORE_DATA = {
    2005: {
        "net_cash_used_in_financing_activities": -3625,
        "change_in_short_term_debt": -485,
    },
    2006: {
        "net_cash_used_in_financing_activities": -2061,
        "change_in_short_term_debt": 1135,
    },
    2007: {
        "net_cash_used_in_financing_activities": -2547,
        "change_in_short_term_debt": 1222,
    },
}

# Some decorative (irrelevant) line items to create noise.
NOISE_LINE_ITEMS = [
    "repayment_of_debt",
    "proceeds_from_debt",
    "purchases_of_treasury_stock",
    "reissuances_of_treasury_stock",
    "dividends_paid_to_stockholders",
    "excess_tax_benefits_from_stock_based_compensation",
    "distributions_to_minority_interests_and_other_net",
]


def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS financing_line_items;")
    cur.execute("DROP TABLE IF EXISTS cash_flow_statements;")

    # Create tables
    cur.execute(
        """
        CREATE TABLE cash_flow_statements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL,
            currency TEXT DEFAULT 'USD'
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financing_line_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id INTEGER NOT NULL,
            line_item_name TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY (statement_id) REFERENCES cash_flow_statements(id)
        );
        """
    )

    # Insert cash-flow statements rows first
    for yr in range(2004, 2009):  # a couple of extra years to mislead
        cur.execute(
            "INSERT INTO cash_flow_statements (year) VALUES (?);",
            (yr,),
        )

    # Build a lookup from year to generated statement_id
    cur.execute("SELECT id, year FROM cash_flow_statements;")
    stmt_lookup = {row[1]: row[0] for row in cur.fetchall()}

    # Populate FINANCING line items
    for yr, items in CORE_DATA.items():
        stmt_id = stmt_lookup[yr]

        # Insert the *core* required line item first
        cur.execute(
            """
            INSERT INTO financing_line_items (statement_id, line_item_name, amount)
            VALUES (?, ?, ?);
            """,
            (stmt_id, "net_cash_used_in_financing_activities", items["net_cash_used_in_financing_activities"]),
        )

        # Insert another core but irrelevant item (change_in_short_term_debt)
        cur.execute(
            "INSERT INTO financing_line_items (statement_id, line_item_name, amount) VALUES (?, ?, ?);",
            (stmt_id, "change_in_short_term_debt", items["change_in_short_term_debt"]),
        )

        # Add random noise rows – values are randomised around plausible ranges
        for noise_name in NOISE_LINE_ITEMS:
            random_amount = random.uniform(-4000, 4000)  # in millions USD
            cur.execute(
                "INSERT INTO financing_line_items (statement_id, line_item_name, amount) VALUES (?, ?, ?);",
                (stmt_id, noise_name, round(random_amount, 2)),
            )

    # For the extra years (2004, 2008) – insert *only* noise rows
    for yr in (2004, 2008):
        stmt_id = stmt_lookup[yr]
        for noise_name in NOISE_LINE_ITEMS + ["net_cash_from_operating_activities"]:
            random_amount = random.uniform(-5000, 5000)
            cur.execute(
                "INSERT INTO financing_line_items (statement_id, line_item_name, amount) VALUES (?, ?, ?);",
                (stmt_id, noise_name, round(random_amount, 2)),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(db_path)


if __name__ == "__main__":
    main()
