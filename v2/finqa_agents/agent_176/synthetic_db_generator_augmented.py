import argparse
import sqlite3
import random

# ---------------------------------------------------------------------------
# Augmented Synthetic Database Generator for Operating Expense Scenario
# ---------------------------------------------------------------------------
# The goal is to create a more complex SQLite database that still contains
# the information necessary to answer the question:
#     "the 2011 to 2012 change in equipment and other rents is what percent
#      of the total expense increase in 2012?"
#
# Compared with the simpler database we now:
#   • Store data at a quarterly granularity (4 rows per year-category).
#   • Introduce a dimension table for categories.
#   • Add extra years and categories as noise.
#
# The bug encountered previously came from re-computing the random quarterly
# split twice, which meant `q_amt` was looked-up in a *different* list – thus
# raising `ValueError: <value> is not in list`.  The fix is to compute the
# quarters **once**, keep them in a local variable and iterate with
# `enumerate()` to obtain the quarter index deterministically.
# ---------------------------------------------------------------------------


def _split_into_quarters(year_total: float):
    """Deterministically split a yearly figure into 4 quarterly amounts."""
    random_values = [random.random() for _ in range(4)]
    total_random = sum(random_values)
    fractions = [rv / total_random for rv in random_values]
    # Round to 2 decimals. Adjust last quarter so the sum is exact.
    quarter_amounts = [round(year_total * frac, 2) for frac in fractions]
    diff = round(year_total - sum(quarter_amounts), 2)
    quarter_amounts[-1] += diff
    return quarter_amounts


# Hard-coded quarter splits for the rows that matter for the final answer
_KEY_QUARTERLY_OVERRIDES = {
    ("equipment and other rents", 2011): [290, 285, 295, 297],   # sum 1167
    ("equipment and other rents", 2012): [300, 298, 301, 298],   # sum 1197
    ("total", 2011): [3400, 3403, 3465, 3565],                  # sum 13833
    ("total", 2012): [3500, 3520, 3550, 3611],                  # sum 14181
}

# Base yearly numbers (taken from the scenario table)
_YEARLY_BASIS = {
    "compensation and benefits": {2011: 4681, 2012: 4685},
    "fuel": {2011: 3581, 2012: 3608},
    "purchased services and materials": {2011: 2005, 2012: 2143},
    "depreciation": {2011: 1617, 2012: 1760},
    "equipment and other rents": {2011: 1167, 2012: 1197},
    "other": {2011: 782, 2012: 788},
    "total": {2011: 13833, 2012: 14181},
}

_NOISE_CATEGORIES = ["marketing", "insurance", "legal settlements"]
_NOISE_YEARS = [2010, 2013]  # additional years for legitimate categories


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    random.seed(42)  # ensure reproducibility

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables if any
    cur.execute("DROP TABLE IF EXISTS expense_quarterly")
    cur.execute("DROP TABLE IF EXISTS expense_categories")

    # Dimension table for cost categories
    cur.execute(
        """
        CREATE TABLE expense_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
        """
    )

    # Fact table: quarterly expense amounts
    cur.execute(
        """
        CREATE TABLE expense_quarterly (
            category_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            quarter     INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            amount_mn   REAL    NOT NULL,
            PRIMARY KEY (category_id, year, quarter),
            FOREIGN KEY (category_id) REFERENCES expense_categories(id)
        )
        """
    )

    # Insert all categories (real + noise) into dimension table
    all_categories = list(_YEARLY_BASIS.keys()) + _NOISE_CATEGORIES
    for cat in all_categories:
        cur.execute("INSERT INTO expense_categories (name) VALUES (?)", (cat,))

    # Helper to fetch category id quickly
    def cat_id(name: str) -> int:
        cur.execute("SELECT id FROM expense_categories WHERE name = ?", (name,))
        return cur.fetchone()[0]

    # ---------------------------------------------------------------------
    # Insert core data (2011 & 2012) – split into quarters
    # ---------------------------------------------------------------------
    for category, yearly in _YEARLY_BASIS.items():
        for year, total in yearly.items():
            quarters = _KEY_QUARTERLY_OVERRIDES.get((category, year)) or _split_into_quarters(total)
            for q_idx, amt in enumerate(quarters, start=1):
                cur.execute(
                    "INSERT INTO expense_quarterly (category_id, year, quarter, amount_mn) VALUES (?, ?, ?, ?)",
                    (cat_id(category), year, q_idx, amt),
                )

    # ---------------------------------------------------------------------
    # Insert noise data – random totals, extra years & categories
    # ---------------------------------------------------------------------
    # 1) Completely new categories for 4 years (2010-2013)
    for noise_cat in _NOISE_CATEGORIES:
        base_total = random.randint(100, 800)
        growth = random.uniform(0.9, 1.2)
        for year in range(2010, 2014):
            total = round(base_total * (growth ** (year - 2010)), 2)
            quarters = _split_into_quarters(total)
            for q_idx, amt in enumerate(quarters, start=1):
                cur.execute(
                    "INSERT INTO expense_quarterly (category_id, year, quarter, amount_mn) VALUES (?, ?, ?, ?)",
                    (cat_id(noise_cat), year, q_idx, amt),
                )

    # 2) Legitimate categories but irrelevant years (2010 & 2013)
    for category in _YEARLY_BASIS.keys():
        for year in _NOISE_YEARS:
            # fabricate plausible totals around the 2011 value
            reference_val = _YEARLY_BASIS[category].get(2011, 1000)
            total = round(reference_val * random.uniform(0.8, 1.2), 2)
            quarters = _split_into_quarters(total)
            for q_idx, amt in enumerate(quarters, start=1):
                cur.execute(
                    "INSERT INTO expense_quarterly (category_id, year, quarter, amount_mn) VALUES (?, ?, ?, ?)",
                    (cat_id(category), year, q_idx, amt),
                )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
