import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic DB generator (base version)
# ---------------------------------------------------------------------------
# The purpose of this script is to create the minimum database structure that
# allows the question "what percentage on net assets acquired is due to
# goodwill?" to be answered programmatically.  We only store those data points
# that are strictly required for the calculation.
#
# Database: SQLite
# File: provided via --output (default: synthetic_finance.db)
#
# Schema
# ======
# Table: purchase_price_allocation
#   item   TEXT PRIMARY KEY   -- description of the line item
#   amount REAL               -- dollar amount in millions (exactly as given)
# ---------------------------------------------------------------------------

RAW_DATA = {
    "cash": 116,
    "accounts_receivable": 278,
    "inventory": 124,
    "other_current_assets": 41,
    "property_plant_and_equipment": 2549,
    "intangible_assets_subject_to_amortization": 166,
    "intangible_assets_indefinite_lived": 5,
    "regulatory_assets": 201,
    "other_noncurrent_assets": 58,
    "current_liabilities": -401,  # negative values are stored as-is
    "non_recourse_debt": -1255,
    "deferred_taxes": -558,
    "regulatory_liabilities": -117,
    "other_noncurrent_liabilities": -195,
    "redeemable_preferred_stock": -18,
    "net_identifiable_assets_acquired": 994,
    "goodwill": 2489,
    "net_assets_acquired": 3483,
}


def create_db(path: str):
    """Create the SQLite database and populate the single required table."""

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Make it idempotent – drop the table if it exists.
    cur.execute("DROP TABLE IF EXISTS purchase_price_allocation")

    # Create schema.
    cur.execute(
        """
        CREATE TABLE purchase_price_allocation (
            item   TEXT PRIMARY KEY,
            amount REAL
        )
        """
    )

    # Bulk insert the raw rows.
    cur.executemany(
        "INSERT INTO purchase_price_allocation (item, amount) VALUES (?, ?)",
        RAW_DATA.items(),
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite file will be written.",
    )
    args = parser.parse_args()

    create_db(args.output)
