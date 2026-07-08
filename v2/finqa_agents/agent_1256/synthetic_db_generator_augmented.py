import argparse
import os
import sqlite3
from random import randint, uniform

"""
Synthetic Database Generator – Augmented Version (Step 5)
--------------------------------------------------------
This script creates a *richer* SQLite database than the minimal one produced in
step 2.  Extra complexity is introduced via additional tables, extra (mostly
irrelevant) rows, and a more realistic separation of data.  The information
needed to answer the question is **still present**, but the agent will need to
navigate a less-trivial schema.

Schema (v2 – augmented)
=======================
1. entities
   • entity_id INTEGER PRIMARY KEY
   • name TEXT                     – e.g., "JPMorgan Chase & Co."

2. capital_metrics
   • id INTEGER PRIMARY KEY AUTOINCREMENT
   • entity_id INTEGER            – FK → entities.entity_id
   • year INTEGER                
   • metric_code TEXT             – canonical metric identifier
   • value REAL                  

3. adjustment_details
   • id INTEGER PRIMARY KEY AUTOINCREMENT
   • entity_id INTEGER            – FK → entities.entity_id
   • year INTEGER
   • adjustment_type TEXT         – e.g., "AOCI"
   • component TEXT               – e.g., "AFS_Pension_OPEB"
   • value REAL

(For realism we also sprinkle unrelated metrics & adjustments for other
entities/years.)

Data required for the answer (highlighted):
------------------------------------------
• entity: "JPMorgan Chase & Co." (entity_id = 1)
• year = 2012
  – capital_metrics.metric_code == "tier1_common_basel_i"   → 140 342
  – adjustment_details.adjustment_type == "AOCI" AND
    component == "AFS_Pension_OPEB"                           → 4 077

Anything else that is inserted is *noise*.
"""

# ---------------------------------------------------------------------------
# Constants – canonical values required for the question
# ---------------------------------------------------------------------------
JPM_ENTITY_NAME = "JPMorgan Chase & Co."
JPM_ENTITY_ID = 1  # keep fixed for simplicity

TIER1_COMMON_BASEL_I_2012 = 140_342
AOCI_ADJ_AFS_PENSION_OPEB_2012 = 4_077

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a fresh SQLite connection, deleting any existing DB first."""
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Enable foreign keys (SQLite disables by default)
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE entities (
            entity_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE capital_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_code TEXT NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities (entity_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE adjustment_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            adjustment_type TEXT NOT NULL,
            component TEXT NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities (entity_id)
        );
        """
    )

    conn.commit()


def insert_core_jpm_data(conn: sqlite3.Connection):
    """Insert the rows that are strictly required to answer the question."""
    cur = conn.cursor()

    # 1) Entity row
    cur.execute(
        "INSERT INTO entities (entity_id, name) VALUES (?, ?);",
        (JPM_ENTITY_ID, JPM_ENTITY_NAME),
    )

    # 2) Tier-1 Common (Basel I) metric for 2012
    cur.execute(
        """
        INSERT INTO capital_metrics (entity_id, year, metric_code, value)
        VALUES (?, ?, ?, ?);
        """,
        (JPM_ENTITY_ID, 2012, "tier1_common_basel_i", TIER1_COMMON_BASEL_I_2012),
    )

    # 3) AOCI adjustment row (AFS + Pension/OPEB) for 2012
    cur.execute(
        """
        INSERT INTO adjustment_details (entity_id, year, adjustment_type, component, value)
        VALUES (?, ?, ?, ?, ?);
        """,
        (
            JPM_ENTITY_ID,
            2012,
            "AOCI",
            "AFS_Pension_OPEB",
            AOCI_ADJ_AFS_PENSION_OPEB_2012,
        ),
    )

    conn.commit()


def insert_distractor_data(conn: sqlite3.Connection):
    """Populate the DB with additional rows that are irrelevant to the answer."""
    cur = conn.cursor()

    # Create a couple of other entities (Bank A, Bank B)
    other_entities = [
        (2, "Global Bank Corp."),
        (3, "Regional Financial LLC"),
    ]
    cur.executemany("INSERT INTO entities (entity_id, name) VALUES (?, ?);", other_entities)

    # Generate random metrics for years 2011–2014 for these entities (noise)
    metric_codes = [
        "tier1_common_basel_i",
        "risk_weighted_assets_basel_i",
        "tier1_common_basel_iii",
        "net_income",
    ]

    rows_capital = []
    for entity_id in [2, 3]:
        for year in range(2011, 2015):
            for m in metric_codes:
                value = round(uniform(10_000, 500_000), 2)
                rows_capital.append((entity_id, year, m, value))
    cur.executemany(
        "INSERT INTO capital_metrics (entity_id, year, metric_code, value) VALUES (?, ?, ?, ?);",
        rows_capital,
    )

    # Random adjustment details for noise
    adj_types = ["AOCI", "CreditValuation", "MarketRisk"]
    components = [
        "AFS_Pension_OPEB",
        "Goodwill_Intangibles",
        "DeferredTaxAssets",
        "Securitization_Exposure",
    ]

    rows_adjust = []
    for entity_id in [1, 2, 3]:
        for year in range(2011, 2015):
            # Skip the specific adjustment already inserted for JPM 2012 to avoid duplication.
            for _ in range(3):
                atype = adj_types[randint(0, len(adj_types) - 1)]
                comp = components[randint(0, len(components) - 1)]
                # Avoid inserting exact duplicate of the required row
                if entity_id == 1 and year == 2012 and atype == "AOCI" and comp == "AFS_Pension_OPEB":
                    continue
                value = round(uniform(-10_000, 10_000), 2)
                rows_adjust.append((entity_id, year, atype, comp, value))

    cur.executemany(
        """
        INSERT INTO adjustment_details (entity_id, year, adjustment_type, component, value)
        VALUES (?, ?, ?, ?, ?);
        """,
        rows_adjust,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (v2).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        insert_core_jpm_data(conn)
        insert_distractor_data(conn)
        print(f"Augmented synthetic DB created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
