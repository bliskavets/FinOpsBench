import argparse
import sqlite3
from random import randint, seed

"""synthetic_db_generator_augmented.py

This augmented version of the DB generator purposefully makes the underlying
schema more articulated than the minimal one used in the initial steps.
The goal is to increase the amount of reasoning (and potential traps!) an
agent must go through in order to collect all the numbers required to answer
our question.

Schema overview (all amounts expressed in *millions* of U.S. dollars):

1. obligation_category
   -----------------------------------------------------------
   | id  | name                              | is_relevant |
   -----------------------------------------------------------
   Primary-key table that lists *all* contractual-obligation categories
   recorded by the company.  The boolean flag `is_relevant` marks whether the
   category is actually part of the official disclosure table that our task is
   built around.  Extra, irrelevant categories are inserted to misguide
   superficial strategies.

2. payment_period
   -----------------------------------------------------------
   | code    | description            | sort_order |
   -----------------------------------------------------------
   Lookup table enumerating the various payment horizons.  The `sort_order`
   column can be used for deterministic ordering.

3. payments_schedule
   -------------------------------------------------------------------------
   | id | category_id (FK) | period_code (FK) | amount_millions |
   -------------------------------------------------------------------------
   Fact table storing one row per (category, period).  **All** official
   categories have exactly five rows (one per period), while decoy categories
   have a random subset — another potential pitfall for careless agents.

The information needed to compute the final answer is therefore spread across
*three* tables and requires at least two JOIN operations to collect.
"""

###############################################################################
# Source data (taken from the scenario)                                       #
###############################################################################

# Official categories and their figures (in millions)
OFFICIAL_DATA = [
    (
        "operating lease obligations",
        {
            "LT1Y": 229,
            "Y1_3": 314,
            "Y3_5": 171,
            "GT5Y": 121,
            "TOTAL": 835,
        },
    ),
    (
        "capital purchase obligations",
        {
            "LT1Y": 7888,
            "Y1_3": 795,
            "Y3_5": 345,
            "GT5Y": 1,
            "TOTAL": 9029,
        },
    ),
    (
        "other purchase obligations and commitments",
        {
            "LT1Y": 1272,
            "Y1_3": 1781,
            "Y3_5": 178,
            "GT5Y": 18,
            "TOTAL": 3249,
        },
    ),
    (
        "tax obligations",
        {
            "LT1Y": 143,
            "Y1_3": 426,
            "Y3_5": 1234,
            "GT5Y": 2929,
            "TOTAL": 4732,
        },
    ),
    (
        "long-term debt obligations",
        {
            "LT1Y": 1518,
            "Y1_3": 7583,
            "Y3_5": 6173,
            "GT5Y": 24913,
            "TOTAL": 40187,
        },
    ),
    (
        "other long-term liabilities",
        {
            "LT1Y": 722,
            "Y1_3": 708,
            "Y3_5": 95,
            "GT5Y": 101,
            "TOTAL": 1626,
        },
    ),
]

# A handful of extra, *irrelevant* categories to make the playground noisier.
# We generate completely bogus numbers here — they must *not* influence the
# correct answer if the agent selects the right rows.
IRRELEVANT_CATEGORIES = [
    "short-term accruals",
    "employee benefit obligations",
    "vendor financing arrangements",
    "environmental remediation reserves",
]

###############################################################################
# Helper functions                                                            #
###############################################################################

def _create_schema(cur):
    """Create all tables for the augmented schema."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS payments_schedule;
        DROP TABLE IF EXISTS payment_period;
        DROP TABLE IF EXISTS obligation_category;

        CREATE TABLE obligation_category (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT    NOT NULL UNIQUE,
            is_relevant  INTEGER NOT NULL CHECK (is_relevant IN (0,1))
        );

        CREATE TABLE payment_period (
            code        TEXT PRIMARY KEY,
            description TEXT NOT NULL,
            sort_order  INTEGER NOT NULL
        );

        CREATE TABLE payments_schedule (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id       INTEGER NOT NULL,
            period_code       TEXT    NOT NULL,
            amount_millions   INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_category(id),
            FOREIGN KEY (period_code) REFERENCES payment_period(code)
        );
        """
    )


def _populate_lookup_tables(cur):
    """Insert rows into the payment_period lookup table."""
    periods = [
        ("LT1Y", "Payments due in less than 1 year", 1),
        ("Y1_3", "Payments due in 1–3 years", 2),
        ("Y3_5", "Payments due in 3–5 years", 3),
        ("GT5Y", "Payments due in more than 5 years", 4),
        ("TOTAL", "Total payments across all periods", 5),
    ]
    cur.executemany(
        "INSERT INTO payment_period (code, description, sort_order) VALUES (?,?,?)",
        periods,
    )


def _insert_categories(cur):
    """Insert both official and irrelevant categories into obligation_category.

    Returns a mapping:  {category_name -> category_id}
    """
    mapping = {}

    # First, official categories (is_relevant == 1)
    cur.executemany(
        "INSERT INTO obligation_category (name, is_relevant) VALUES (?,1)",
        [(name,) for name, _ in OFFICIAL_DATA],
    )

    # Then, irrelevant ones (is_relevant == 0)
    cur.executemany(
        "INSERT INTO obligation_category (name, is_relevant) VALUES (?,0)",
        [(name,) for name in IRRELEVANT_CATEGORIES],
    )

    # Fetch back the IDs
    cur.execute("SELECT id, name FROM obligation_category")
    for cat_id, name in cur.fetchall():
        mapping[name] = cat_id

    return mapping


def _insert_payments(cur, category_id_map):
    """Populate payments_schedule for *both* official and irrelevant categories.

    For official categories we insert the exact, scenario-based numbers.
    For irrelevant ones we generate random rows (possibly with missing
    periods) to add further noise.
    """

    # 1. Official categories
    for name, period_dict in OFFICIAL_DATA:
        cat_id = category_id_map[name]
        rows = [
            (
                cat_id,
                period_code,
                amount,
            )
            for period_code, amount in period_dict.items()
        ]
        cur.executemany(
            "INSERT INTO payments_schedule (category_id, period_code, amount_millions) VALUES (?,?,?)",
            rows,
        )

    # 2. Irrelevant categories — random noise
    seed(42)  # deterministic pseudo-randomness for reproducibility
    period_codes = ["LT1Y", "Y1_3", "Y3_5", "GT5Y", "TOTAL"]
    for name in IRRELEVANT_CATEGORIES:
        cat_id = category_id_map[name]
        # Create between 2 and 5 random period rows
        chosen_periods = sorted(period_codes[:])
        # Possibly remove some period codes to create incomplete data
        for _ in range(randint(0, 3)):
            if len(chosen_periods) > 2:
                chosen_periods.pop(randint(0, len(chosen_periods) - 1))
        rows = [
            (
                cat_id,
                p,
                randint(50, 5000),  # totally arbitrary numbers
            )
            for p in chosen_periods
        ]
        cur.executemany(
            "INSERT INTO payments_schedule (category_id, period_code, amount_millions) VALUES (?,?,?)",
            rows,
        )


###############################################################################
# Public entry point                                                          #
###############################################################################

def create_augmented_db(path: str):
    """Create (or overwrite) the SQLite DB at *path* with the augmented schema."""
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_lookup_tables(cur)
    id_map = _insert_categories(cur)
    _insert_payments(cur, id_map)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
