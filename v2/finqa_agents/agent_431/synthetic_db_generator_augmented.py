import argparse
import os
import random
import sqlite3
from typing import List, Tuple

# --------------------------- CONSTANTS & FIXTURES ---------------------------

MARATHON_COMPANY_NAME = "Marathon Oil Corporation"
OTHER_COMPANIES = [
    "Example Refining Co.",
    "Acme Energy LLC",
    "Global PetroChem Inc.",
]

# Period labels that appear in the disclosure
PERIOD_LABELS = [
    "2010",
    "2011",
    "2012",
    "2013",
    "2014",
    "later_years",
    "total",  # aggregated figure
]

LEASE_TYPES = [
    "operating",
    "capital",
]

# Ground-truth numeric figures (in millions) for MARATHON that are required to
# answer the question.  These values reproduce the disclosure exactly.
MARATHON_OPERATING_OBLIGATIONS = {
    "2010": 165,
    "2011": 140,
    "2012": 121,
    "2013": 102,
    "2014": 84,
    "later_years": 313,
    "total": 909,
}

MARATHON_CAPITAL_OBLIGATIONS = {
    "2010": 46,
    "2011": 45,
    "2012": 58,
    "2013": 44,
    "2014": 44,
    "later_years": 466,
    "total": 703,
}

# ----------------------------------------------------------------------------
#                              SCHEMA CREATION
# ----------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection) -> None:
    """Create an augmented schema that deliberately splits information across
    multiple, normalised tables.  This forces an agent to perform JOIN-like
    reasoning through the tool abstraction layer.
    """
    cur = conn.cursor()

    # Companies master table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE
        )
        """
    )

    # Periods dimension table (one row per period label)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT NOT NULL UNIQUE      -- e.g. '2010', 'total', …
        )
        """
    )

    # Lease type dimension table (operating vs. capital)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE      -- 'operating', 'capital'
        )
        """
    )

    # Fact table storing the actual obligation amounts.  Composite uniqueness
    # ensures no duplicates for any (company, lease_type, period) triple.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_obligations (
            company_id      INTEGER NOT NULL,
            lease_type_id   INTEGER NOT NULL,
            period_id       INTEGER NOT NULL,
            amount_millions REAL    NOT NULL,
            UNIQUE (company_id, lease_type_id, period_id),
            FOREIGN KEY (company_id)    REFERENCES companies(id),
            FOREIGN KEY (lease_type_id) REFERENCES lease_types(id),
            FOREIGN KEY (period_id)     REFERENCES periods(id)
        )
        """
    )

    # A small settings table to encode meta information such as the period that
    # corresponds to the *current* bucket for a given company.  This adds one
    # extra indirection hop to reach the relevant figure.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_settings (
            company_id  INTEGER NOT NULL,
            setting_key TEXT    NOT NULL,
            setting_val TEXT    NOT NULL,
            UNIQUE(company_id, setting_key),
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    conn.commit()

# ----------------------------------------------------------------------------
#                              DATA POPULATION
# ----------------------------------------------------------------------------

def insert_dimension_rows(conn: sqlite3.Connection) -> Tuple[int, List[int], List[int]]:
    """Populate the dimension tables and return the generated IDs.

    Returns
    -------
    marathon_company_id : int
        Primary-key ID of Marathon in the *companies* table.
    lease_type_ids      : List[int]
        The IDs of lease types in the order of LEASE_TYPES.
    period_ids          : List[int]
        The IDs of periods in the order of PERIOD_LABELS.
    """
    cur = conn.cursor()

    # Companies
    cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?)", (MARATHON_COMPANY_NAME,))
    for other in OTHER_COMPANIES:
        cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?)", (other,))
    conn.commit()
    cur.execute("SELECT id FROM companies WHERE name = ?", (MARATHON_COMPANY_NAME,))
    marathon_company_id = cur.fetchone()[0]

    # Lease types
    lease_type_ids = []
    for lt in LEASE_TYPES:
        cur.execute("INSERT OR IGNORE INTO lease_types(name) VALUES (?)", (lt,))
    conn.commit()
    for lt in LEASE_TYPES:
        cur.execute("SELECT id FROM lease_types WHERE name = ?", (lt,))
        lease_type_ids.append(cur.fetchone()[0])

    # Periods
    period_ids = []
    for label in PERIOD_LABELS:
        cur.execute("INSERT OR IGNORE INTO periods(label) VALUES (?)", (label,))
    conn.commit()
    for label in PERIOD_LABELS:
        cur.execute("SELECT id FROM periods WHERE label = ?", (label,))
        period_ids.append(cur.fetchone()[0])

    return marathon_company_id, lease_type_ids, period_ids


def generate_distractor_amount(base: float) -> float:
    """Generate a pseudo-random figure that *looks* realistic but is unrelated
    to the ground-truth value.  Adds noise for other companies so that the DB
    is not trivially filterable by a single query.
    """
    # Vary within ±40% of the base, round to the nearest million.
    variation = base * random.uniform(-0.4, 0.4)
    return round(base + variation)


def populate_marathon_obligations(conn: sqlite3.Connection, marathon_id: int, lease_type_ids: dict, period_ids: dict):
    cur = conn.cursor()

    # Operating leases
    for period_label, amount in MARATHON_OPERATING_OBLIGATIONS.items():
        cur.execute(
            """
            INSERT OR REPLACE INTO lease_obligations (company_id, lease_type_id, period_id, amount_millions)
            VALUES (?, ?, ?, ?)
            """,
            (
                marathon_id,
                lease_type_ids["operating"],
                period_ids[period_label],
                amount,
            ),
        )

    # Capital leases
    for period_label, amount in MARATHON_CAPITAL_OBLIGATIONS.items():
        cur.execute(
            """
            INSERT OR REPLACE INTO lease_obligations (company_id, lease_type_id, period_id, amount_millions)
            VALUES (?, ?, ?, ?)
            """,
            (
                marathon_id,
                lease_type_ids["capital"],
                period_ids[period_label],
                amount,
            ),
        )
    conn.commit()


def populate_other_companies(conn: sqlite3.Connection, marathon_id: int, lease_type_ids: dict, period_ids: dict):
    """Insert randomised (irrelevant) lease data for the distractor companies."""
    cur = conn.cursor()

    # Fetch IDs of all companies except Marathon
    cur.execute("SELECT id FROM companies WHERE id != ?", (marathon_id,))
    other_ids = [row[0] for row in cur.fetchall()]

    for comp_id in other_ids:
        for lease_type_name, lease_type_id in lease_type_ids.items():
            for period_label, period_id in period_ids.items():
                # Base the random figure roughly on Marathon's *capital* figures just for scale
                base = MARATHON_CAPITAL_OBLIGATIONS.get(period_label, 50)
                amount = generate_distractor_amount(base)
                cur.execute(
                    """
                    INSERT OR REPLACE INTO lease_obligations (company_id, lease_type_id, period_id, amount_millions)
                    VALUES (?, ?, ?, ?)
                    """,
                    (comp_id, lease_type_id, period_id, amount),
                )
    conn.commit()


def set_company_settings(conn: sqlite3.Connection, marathon_id: int):
    """Define the mapping for Marathon that says which period represents the
    *current* obligation bucket.  Encoded as a setting to add indirection.
    """
    cur = conn.cursor()
    cur.execute(
        "INSERT OR REPLACE INTO company_settings (company_id, setting_key, setting_val) VALUES (?, ?, ?)",
        (marathon_id, "current_period", "2010"),
    )
    conn.commit()

# ----------------------------------------------------------------------------
#                                 MAIN ENTRY
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic DB for the Marathon lease scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Location where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Remove old file if present to avoid stale state
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        # 1. Schema
        create_tables(conn)

        # 2. Dimensions
        marathon_id, lease_type_id_list, period_id_list = insert_dimension_rows(conn)
        lease_type_ids = dict(zip(LEASE_TYPES, lease_type_id_list))
        period_ids = dict(zip(PERIOD_LABELS, period_id_list))

        # 3. Fact data for Marathon (true values)
        populate_marathon_obligations(conn, marathon_id, lease_type_ids, period_ids)

        # 4. Distractor data for other companies – makes the DB richer & noisier
        populate_other_companies(conn, marathon_id, lease_type_ids, period_ids)

        # 5. Meta settings (current period indirection)
        set_company_settings(conn, marathon_id)

    finally:
        conn.close()


if __name__ == "__main__":
    main()
