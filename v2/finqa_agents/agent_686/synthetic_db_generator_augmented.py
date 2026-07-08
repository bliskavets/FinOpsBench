import argparse
import os
import sqlite3
import random
from datetime import datetime, timedelta

###############################################################################
# Synthetic Finance DB – Augmented (hard-mode) version                        #
###############################################################################
# This script produces a richer SQLite database than the simple version.      #
#                                                                             #
#  • Multiple acquisitions are stored (only one is relevant to the question). #
#  • Allocation data are normalised across several tables, adding hops.       #
#  • Irrelevant noise rows are inserted to potentially distract an agent.     #
#                                                                             #
# The focal acquisition is Synopsys’ purchase of Magma Design Automation.      #
###############################################################################

################################################################################
# Helper functions                                                             #
################################################################################

def rnd_date(start_year: int = 2005, end_year: int = 2023):
    """Return a random ISO-formatted date between the given years."""
    start_dt = datetime(start_year, 1, 1)
    end_dt = datetime(end_year, 12, 31)
    delta = end_dt - start_dt
    random_days = random.randint(0, delta.days)
    return (start_dt + timedelta(days=random_days)).strftime("%Y-%m-%d")

################################################################################
# Schema creation                                                              #
################################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Master list of acquisitions (one-to-many with allocation_line_items)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquirer TEXT NOT NULL,
            target TEXT NOT NULL,
            announcement_date TEXT NOT NULL,
            deal_status TEXT DEFAULT 'Closed',
            total_purchase_consideration_thousands REAL,
            total_purchase_allocation_thousands REAL
        );
        """
    )

    # Individual allocation line-items (normalised)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allocation_line_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            amount_thousands REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # A lookup table to categorise each line item (adds another potential hop)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS line_item_categories (
            line_item TEXT PRIMARY KEY,
            category TEXT NOT NULL
        );
        """
    )

    conn.commit()

################################################################################
# Data population                                                              #
################################################################################

def insert_line_item_category(conn: sqlite3.Connection, line_item: str, category: str):
    conn.execute(
        "INSERT OR IGNORE INTO line_item_categories (line_item, category) VALUES (?, ?);",
        (line_item, category),
    )


def populate_synopsys_magma(conn: sqlite3.Connection):
    """Insert the *relevant* acquisition (Synopsys ⟶ Magma)."""

    syn_acq = (
        "Synopsys, Inc.",
        "Magma Design Automation, Inc.",
        "2012-02-22",
        "Closed",
        550_234,  # consideration (thousands)
        550_234,  # allocation (thousands)
    )

    cur = conn.execute(
        """INSERT INTO acquisitions
               (acquirer, target, announcement_date, deal_status,
                total_purchase_consideration_thousands, total_purchase_allocation_thousands)
               VALUES (?, ?, ?, ?, ?, ?);""",
        syn_acq,
    )
    acq_id = cur.lastrowid

    # Core allocation rows (values in thousands)
    line_items = [
        (acq_id, "cash_paid", 543_437),
        (acq_id, "fair_value_of_assumed_equity_awards", 6_797),
        (acq_id, "goodwill", 316_263),
        (acq_id, "identifiable_intangibles", 184_300),
        (acq_id, "cash_and_other_assets", 116_265),
        (acq_id, "debt_and_liabilities_assumed", -66_594),
        (acq_id, "total_purchase_allocation", 550_234),
    ]
    conn.executemany(
        "INSERT INTO allocation_line_items (acquisition_id, line_item, amount_thousands) VALUES (?, ?, ?);",
        line_items,
    )

    # register line-item categories for later use (noise + utility)
    for li, cat in [
        ("goodwill", "intangible_assets"),
        ("identifiable_intangibles", "intangible_assets"),
        ("cash_paid", "cash_consideration"),
        ("debt_and_liabilities_assumed", "liabilities"),
        ("total_purchase_allocation", "summary"),
    ]:
        insert_line_item_category(conn, li, cat)

    conn.commit()


def _ensure_company_pairs(n: int) -> list:
    """Return at least *n* (acquirer, target) tuples. If the built-in list is
    too short, generate placeholder company pairs to reach *n*."""
    base_pairs = [
        ("AlphaTech", "DeltaSoft"),
        ("GammaCorp", "BetaSystems"),
        ("Omicron LLC", "ZetaWare"),
        ("Venturis", "Helix Labs"),
        ("Nimbus Holdings", "Stratus AI"),
    ]
    if n <= len(base_pairs):
        random.shuffle(base_pairs)
        return base_pairs[:n]

    # Need to create additional placeholder pairs
    extra_needed = n - len(base_pairs)
    extra_pairs = []
    for i in range(extra_needed):
        acq = f"PlaceholderCorp{i+1}"
        tgt = f"TargetEntity{i+1}"
        extra_pairs.append((acq, tgt))
    random.shuffle(base_pairs)
    return base_pairs + extra_pairs


def populate_noise_acquisitions(conn: sqlite3.Connection, n: int = 4):
    """Insert *n* additional random acquisitions to act as distractors."""

    companies = _ensure_company_pairs(n)
    random.shuffle(companies)

    for i in range(n):
        acquirer, target = companies[i]
        consideration = random.randint(100_000, 900_000)  # in thousands
        allocation_total = consideration  # keep equal for simplicity
        cur = conn.execute(
            """INSERT INTO acquisitions
                   (acquirer, target, announcement_date, deal_status,
                    total_purchase_consideration_thousands, total_purchase_allocation_thousands)
                   VALUES (?, ?, ?, 'Closed', ?, ?);""",
            (acquirer, target, rnd_date(), consideration, allocation_total),
        )
        acq_id = cur.lastrowid

        # Fabricate some allocation line-items (amounts that sum to allocation_total roughly)
        goodwill = random.randint(int(0.2 * allocation_total), int(0.6 * allocation_total))
        intangibles = random.randint(int(0.1 * allocation_total), int(0.3 * allocation_total))
        cash_paid = random.randint(int(0.1 * allocation_total), int(0.4 * allocation_total))
        liabilities = -random.randint(10_000, 100_000)
        total_row = allocation_total

        line_items = [
            (acq_id, "goodwill", goodwill),
            (acq_id, "identifiable_intangibles", intangibles),
            (acq_id, "cash_paid", cash_paid),
            (acq_id, "debt_and_liabilities_assumed", liabilities),
            (acq_id, "total_purchase_allocation", total_row),
        ]
        conn.executemany(
            "INSERT INTO allocation_line_items (acquisition_id, line_item, amount_thousands) VALUES (?, ?, ?);",
            line_items,
        )

    conn.commit()

################################################################################
# Main entry-point                                                             #
################################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance database for agent tasks."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Remove any existing file
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        populate_synopsys_magma(conn)
        # Increase noise to make the environment harder – ensure we have pairs for all
        populate_noise_acquisitions(conn, n=6)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
