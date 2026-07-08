import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

############################################################
# synthetic_db_generator_augmented.py
# ----------------------------------------------------------
# This script builds a more elaborate SQLite database than
# the minimal one created in the first phase of the project.
# The augmented schema purposefully introduces several extra
# tables, columns and rows that are NOT required to answer
# the target question, thereby creating potential "traps"
# for agentic models that do not follow the optimal plan.
############################################################

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------
# Helper functions
# ---------------------------------------------------------

def get_connection(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection (overwrites existing DB)."""
    # Ensure the directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # High-level property categories
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS property_category (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Annual NOI (net operating income) summary by category
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS property_financial_summary (
            id INTEGER PRIMARY KEY,
            category_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            noi INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES property_category(id)
        );
        """
    )

    # Individual properties — one row per property / asset
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS property_asset (
            id INTEGER PRIMARY KEY,
            category_id INTEGER NOT NULL,
            lease_type TEXT NOT NULL,
            location TEXT,
            square_feet INTEGER,
            FOREIGN KEY(category_id) REFERENCES property_category(id)
        );
        """
    )

    # Additional noisy/irrelevant tables --------------------------------------------------
    # These are meant to increase complexity but are not used by the correct plan.

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tenant (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            credit_rating TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_contract (
            id INTEGER PRIMARY KEY,
            asset_id INTEGER NOT NULL,
            tenant_id INTEGER NOT NULL,
            start_date TEXT,
            end_date TEXT,
            annual_rent INTEGER,
            FOREIGN KEY(asset_id) REFERENCES property_asset(id),
            FOREIGN KEY(tenant_id) REFERENCES tenant(id)
        );
        """
    )

    conn.commit()


def insert_categories(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    """Insert property categories and return list of (id, name)."""
    categories = [
        (1, "triple-net"),
        (2, "seniors housing operating"),
        (3, "outpatient medical"),
        (4, "rehab center"),  # noise
        (5, "acute care hospital"),  # noise
    ]
    cur.executemany("INSERT INTO property_category (id, name) VALUES (?, ?);", categories)
    return categories


def insert_financial_summary(cur: sqlite3.Cursor, categories: List[Tuple[int, str]]):
    """Populate property_financial_summary with synthetic NOI numbers."""
    fiscal_year = 2017
    cat_to_noi = {
        "triple-net": 967_084,
        "seniors housing operating": 880_026,
        "outpatient medical": 384_068,
        # Noise categories with arbitrary NOI values
        "rehab center": 120_000,
        "acute care hospital": 645_000,
    }
    rows = [
        (cat_id, fiscal_year, cat_to_noi[name]) for cat_id, name in categories
    ]
    cur.executemany(
        "INSERT INTO property_financial_summary (category_id, fiscal_year, noi) VALUES (?, ?, ?);",
        rows,
    )


def _generate_random_location() -> str:
    cities = [
        "Toledo", "San Diego", "Phoenix", "Austin", "Toronto", "London", "Miami", "Seattle",
        "Denver", "Boston", "Chicago", "Atlanta", "Orlando", "Dallas", "Nashville",
    ]
    states = ["OH", "CA", "AZ", "TX", "ON", "UK", "FL", "WA", "CO", "MA", "IL", "GA", "FL", "TX", "TN"]
    idx = random.randint(0, len(cities) - 1)
    return f"{cities[idx]}, {states[idx]}"


def insert_property_assets(cur: sqlite3.Cursor, categories: List[Tuple[int, str]]):
    """Insert one row per property. Generates both relevant and irrelevant data."""
    # Desired counts for the main three categories (must match the counts used in the
    # earlier simple DB so that the final answer remains the same).
    target_counts = {
        "triple-net": 573,
        "seniors housing operating": 443,
        "outpatient medical": 270,
    }

    # Additional noise counts for the two extra categories
    noise_counts = {
        "rehab center": 187,
        "acute care hospital": 92,
    }

    lease_type_overrides = {
        "triple-net": "triple-net lease",
        "seniors housing operating": "operating",
        "outpatient medical": "medical lease",
        "rehab center": "rehab lease",
        "acute care hospital": "acute care lease",
    }

    # Generate rows
    def generate_rows(category_name: str, count: int, category_id: int):
        for _ in range(count):
            yield (
                category_id,
                lease_type_overrides[category_name],
                _generate_random_location(),
                random.randint(20_000, 250_000),  # square feet
            )

    rows = []
    # First, main relevant categories
    for cat_id, name in categories:
        if name in target_counts:
            rows.extend(list(generate_rows(name, target_counts[name], cat_id)))
    # Then, noise categories
    for cat_id, name in categories:
        if name in noise_counts:
            rows.extend(list(generate_rows(name, noise_counts[name], cat_id)))

    cur.executemany(
        """
        INSERT INTO property_asset (category_id, lease_type, location, square_feet)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    # Populate tenant & lease_contract with irrelevant synthetic data (noise)
    _insert_tenants_and_leases(cur)


def _insert_tenants_and_leases(cur: sqlite3.Cursor):
    tenant_names = [
        "Sunrise Senior Living", "Kindred Healthcare", "Brookdale", "HCA Healthcare",
        "Universal Health", "DaVita", "Atria", "Encompass Health",
    ]
    tenant_rows = [(i + 1, name, random.choice(["A", "BBB", "BB", "CCC"])) for i, name in enumerate(tenant_names)]
    cur.executemany("INSERT INTO tenant (id, name, credit_rating) VALUES (?, ?, ?);", tenant_rows)

    # Link a subset of assets (say first 200) to tenants with dummy leases
    cur.execute("SELECT id FROM property_asset LIMIT 200;")
    asset_ids = [row[0] for row in cur.fetchall()]
    lease_rows = []
    for asset_id in asset_ids:
        tenant_id = random.randint(1, len(tenant_names))
        lease_rows.append(
            (
                asset_id,
                tenant_id,
                "2015-01-01",
                "2030-12-31",
                random.randint(500_000, 5_000_000),
            )
        )
    cur.executemany(
        """
        INSERT INTO lease_contract (asset_id, tenant_id, start_date, end_date, annual_rent)
        VALUES (?, ?, ?, ?, ?);
        """,
        lease_rows,
    )


def generate_database(db_path: str = DB_DEFAULT_PATH):
    """Top-level routine to create and populate the augmented SQLite DB."""
    conn = get_connection(db_path)
    try:
        create_tables(conn)
        cur = conn.cursor()

        categories = insert_categories(cur)
        insert_financial_summary(cur, categories)
        insert_property_assets(cur, categories)

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path of the SQLite DB to create")
    args = parser.parse_args()

    # For reproducibility in tests
    random.seed(42)

    generate_database(args.output)
