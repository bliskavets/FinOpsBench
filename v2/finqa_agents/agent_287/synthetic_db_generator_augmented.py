import argparse
import os
import sqlite3
import random
from datetime import datetime, timedelta

"""
This *augmented* database generator introduces extra structure, indirections and
noise compared with the minimal database created in `synthetic_db_generator.py`.
The key facts necessary to answer the target question (percent of total
identifiable net assets for the acquisition of SICOM Systems, Inc.) are still
present, but they now reside in a more elaborate schema and are surrounded by
additional, irrelevant data intended to increase the reasoning depth required
from an agent.
"""

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------

def _reset_db(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    """Create the full augmented schema."""
    # Master data ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id                INTEGER PRIMARY KEY,
            target_name       TEXT NOT NULL,
            announce_date     TEXT NOT NULL,
            close_date        TEXT NOT NULL,
            industry          TEXT,
            region            TEXT,
            total_consideration REAL   -- stored in USD thousands
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_categories (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            balance_type TEXT DEFAULT 'asset'  -- "asset" or "liability" for convenience
        );
        """
    )

    # Detailed line-items ---------------------------------------------
    cur.execute(
        """
        CREATE TABLE asset_line_items (
            id              INTEGER PRIMARY KEY,
            acquisition_id  INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            amount          REAL NOT NULL,   -- always positive; sign carried by balance_type
            currency        TEXT NOT NULL DEFAULT 'USD',
            created_at      TEXT NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions (id),
            FOREIGN KEY (category_id)    REFERENCES asset_categories (id)
        );
        """
    )

    # Add some purely distractor tables --------------------------------
    cur.execute(
        """
        CREATE TABLE employees_retained (
            id              INTEGER PRIMARY KEY,
            acquisition_id  INTEGER NOT NULL,
            headcount       INTEGER,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions (id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE post_merger_integration_issues (
            id              INTEGER PRIMARY KEY,
            acquisition_id  INTEGER,
            issue_type      TEXT,
            status          TEXT,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions (id)
        );
        """
    )


def _seed_categories(cur: sqlite3.Cursor):
    """Insert a superset of categories, not all of which are relevant."""
    categories = [
        ("cash_and_cash_equivalents", "asset"),
        ("property_and_equipment", "asset"),
        ("identified_intangible_assets", "asset"),
        ("goodwill", "asset"),
        ("other_assets", "asset"),
        ("accounts_receivable", "asset"),
        ("inventory", "asset"),
        ("deferred_income_taxes", "liability"),
        ("other_liabilities", "liability"),
        ("total_identifiable_net_assets", "asset"),
        # Additional noise categories
        ("customer_contracts", "asset"),
        ("asset_retirement_obligations", "liability"),
    ]
    cur.executemany(
        "INSERT INTO asset_categories (name, balance_type) VALUES (?, ?)", categories
    )


def _cat_id(cur: sqlite3.Cursor, name: str) -> int:
    """Return the category_id for a given category name (case-insensitive)."""
    cur.execute(
        "SELECT id FROM asset_categories WHERE LOWER(name) = LOWER(?)", (name,)
    )
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Category '{name}' not found in asset_categories.")
    return int(row[0])


def _insert_acquisition(cur: sqlite3.Cursor, acq_id: int, name: str, close_dt: str,
                       industry: str, region: str, consideration: float):
    """Insert one record into acquisitions."""
    announce_dt = (
        datetime.fromisoformat(close_dt) - timedelta(days=random.randint(30, 120))
    ).date().isoformat()
    cur.execute(
        """
        INSERT INTO acquisitions (id, target_name, announce_date, close_date, industry, region, total_consideration)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (acq_id, name, announce_dt, close_dt, industry, region, consideration),
    )


def _insert_line_items(cur: sqlite3.Cursor, acq_id: int, items: dict):
    """Insert multiple asset_line_items for one acquisition.

    items: mapping category_name -> signed amount (USD thousands)
    """
    now_ts = datetime.utcnow().isoformat(timespec="seconds")
    for cat_name, signed_amount in items.items():
        cat_id = _cat_id(cur, cat_name)
        # Store absolute amount; carry sign via balance_type in categories table.
        cur.execute(
            """
            INSERT INTO asset_line_items (acquisition_id, category_id, amount, currency, created_at)
            VALUES (?, ?, ?, 'USD', ?)
            """,
            (
                acq_id,
                cat_id,
                abs(signed_amount),
                now_ts,
            ),
        )


def _populate_data(cur: sqlite3.Cursor):
    """Populate the augmented schema with both relevant and noise data."""
    # 1) SICOM Systems, Inc. (relevant acquisition) --------------------
    sicom_id = 1
    _insert_acquisition(
        cur,
        sicom_id,
        "SICOM Systems, Inc.",
        close_dt="2018-10-17",
        industry="Software",
        region="North America",
        consideration=409_201.0,
    )

    sicom_items = {
        "cash_and_cash_equivalents": 7_540.0,
        "property_and_equipment": 5_943.0,
        "identified_intangible_assets": 188_294.0,
        "other_assets": 22_278.0,
        "deferred_income_taxes": -48_448.0,
        "other_liabilities": -31_250.0,
        "total_identifiable_net_assets": 144_357.0,
        "goodwill": 264_844.0,
        # Some extra noise figures
        "accounts_receivable": 12_500.0,
        "inventory": 3_200.0,
    }
    _insert_line_items(cur, sicom_id, sicom_items)

    # 2) Two additional noise acquisitions -----------------------------
    other_acqs = [
        (
            2,
            "WidgetCo International",
            "2021-06-30",
            "Industrial",
            "Europe",
            350_000.0,
        ),
        (
            3,
            "FinTech ABC Ltd.",
            "2020-09-15",
            "Financial Services",
            "Asia",
            720_500.0,
        ),
    ]

    for acq_id, name, close_dt, industry, region, consideration in other_acqs:
        _insert_acquisition(
            cur,
            acq_id,
            name,
            close_dt=close_dt,
            industry=industry,
            region=region,
            consideration=consideration,
        )
        # create random line items incl. categories of interest but with random numbers
        rnd_items = {}
        for cat_name in [
            "cash_and_cash_equivalents",
            "property_and_equipment",
            "identified_intangible_assets",
            "goodwill",
            "other_assets",
            "deferred_income_taxes",
            "other_liabilities",
            "total_identifiable_net_assets",
        ]:
            # Positive numbers for assets, negative for liab categories that are liabilities
            if cat_name in ("deferred_income_taxes", "other_liabilities"):
                signed = -random.randint(10_000, 60_000)
            else:
                signed = random.randint(5_000, 300_000)
            rnd_items[cat_name] = float(signed)
        _insert_line_items(cur, acq_id, rnd_items)


# --------------------------------------------------------------------------------------
# Public entry point
# --------------------------------------------------------------------------------------

def generate_augmented_db(db_path: str):
    _reset_db(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _seed_categories(cur)
    _populate_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)


if __name__ == "__main__":
    main()
