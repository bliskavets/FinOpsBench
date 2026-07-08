import argparse
import sqlite3
from random import uniform, randint, seed

seed(42)  # deterministic noise for irrelevant rows

# ---------------------------------------------------------------------------
# Core financial data that are actually needed for the question
# ---------------------------------------------------------------------------
COLLATERAL_COMPONENTS_2010 = {
    "cash performance bonds": 3717.0,
    "cash guaranty fund contributions": 231.8,
    "cross-margin arrangements": 79.7,
    "performance collateral for delivery": 10.0,
}

# 2009 numbers (also from the scenario, kept for completeness)
COLLATERAL_COMPONENTS_2009 = {
    "cash performance bonds": 5834.6,
    "cash guaranty fund contributions": 102.6,
    "cross-margin arrangements": 10.6,
    "performance collateral for delivery": 34.1,
}

# Years that will be materialised in the DB (added 2011 with random values
# to increase noise and make the environment less trivial)
YEARS = [2008, 2009, 2010, 2011]

# ---------------------------------------------------------------------------
# Helper – generate random amounts for irrelevant items & years
# ---------------------------------------------------------------------------
IRRELEVANT_ITEMS = [
    "interest income",
    "option premiums",
    "foreign exchange gains",
    "trading fees",
    "technology services revenue",
]


def random_amount():
    """Return a pseudo-random amount in millions that looks realistic."""
    return round(uniform(5.0, 8000.0), 1)


# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # Drop any pre-existing objects (idempotent execution)
    cur.executescript(
        """
        DROP TABLE IF EXISTS aggregated_totals;
        DROP TABLE IF EXISTS balances;
        DROP TABLE IF EXISTS items;
        DROP TABLE IF EXISTS years;
        """
    )

    # Dimension tables
    cur.execute(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL,
            description TEXT
        );
        """
    )

    # Fact table with the atomic amounts
    cur.execute(
        """
        CREATE TABLE balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            amount REAL NOT NULL, -- in millions
            currency TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY (item_id) REFERENCES items(id),
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )

    # Table that stores pre-computed category totals (we will store the total
    # of the four collateral components here, labelled as the
    # "cash_collateral" category). This will force an agent either to derive
    # the total via this table or compute it themselves from `balances`.
    cur.execute(
        """
        CREATE TABLE aggregated_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year_id INTEGER NOT NULL,
            total_amount REAL NOT NULL, -- in millions
            currency TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate dimension tables
    # ---------------------------------------------------------------------
    year_id_map = {}
    for y in YEARS:
        cur.execute("INSERT INTO years (calendar_year) VALUES (?)", (y,))
        year_id_map[y] = cur.lastrowid

    # Insert relevant collateral items first (category = 'collateral_component')
    item_id_map = {}
    for name in COLLATERAL_COMPONENTS_2010.keys():
        cur.execute(
            "INSERT INTO items (name, category, description) VALUES (?,?,?)",
            (name, "collateral_component", f"Component of cash collateral: {name}"),
        )
        item_id_map[name] = cur.lastrowid

    # Insert irrelevant items (category varies)
    for name in IRRELEVANT_ITEMS:
        cur.execute(
            "INSERT INTO items (name, category, description) VALUES (?,?,?)",
            (name, "income_statement", f"Irrelevant P&L item: {name}"),
        )
        item_id_map[name] = cur.lastrowid

    # ---------------------------------------------------------------------
    # Populate fact table `balances`
    # ---------------------------------------------------------------------
    # 1) Collateral components for 2009 and 2010 (exact scenario values)
    for year, data_dict in [(2009, COLLATERAL_COMPONENTS_2009), (2010, COLLATERAL_COMPONENTS_2010)]:
        for item_name, amount in data_dict.items():
            cur.execute(
                "INSERT INTO balances (item_id, year_id, amount) VALUES (?,?,?)",
                (item_id_map[item_name], year_id_map[year], amount),
            )

    # 2) Add a sprinkling of irrelevant data (different years & items)
    for year in YEARS:
        for item_name in IRRELEVANT_ITEMS:
            cur.execute(
                "INSERT INTO balances (item_id, year_id, amount) VALUES (?,?,?)",
                (item_id_map[item_name], year_id_map[year], random_amount()),
            )

    # 3) Add collateral components for the noise years (2008, 2011) with
    #    randomish values so an agent cannot assume only one year exists.
    for year in (2008, 2011):
        for item_name in COLLATERAL_COMPONENTS_2010.keys():
            cur.execute(
                "INSERT INTO balances (item_id, year_id, amount) VALUES (?,?,?)",
                (item_id_map[item_name], year_id_map[year], random_amount()),
            )

    # ---------------------------------------------------------------------
    # Populate aggregated_totals: only the meaningful total for 2010 & 2009
    # ---------------------------------------------------------------------
    total_2010 = sum(COLLATERAL_COMPONENTS_2010.values())  # 4038.5
    total_2009 = sum(COLLATERAL_COMPONENTS_2009.values())  # 5981.9

    for year, total in [(2009, total_2009), (2010, total_2010)]:
        cur.execute(
            "INSERT INTO aggregated_totals (category, year_id, total_amount) VALUES (?,?,?)",
            ("cash_collateral", year_id_map[year], total),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created/over-written",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
