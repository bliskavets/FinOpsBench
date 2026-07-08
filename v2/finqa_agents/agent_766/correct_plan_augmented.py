import argparse
import os
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# First, make sure the *augmented* database schema is actually present.  If
# not, rebuild it using the generator from step-5 so that downstream tool
# calls succeed no matter in what order the evaluation framework invokes the
# files.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"


def is_augmented_schema(conn: sqlite3.Connection) -> bool:
    """Return *True* if the opened DB contains the expected augmented schema.

    We simply test that table `rental_expenses` has the column `company_id`.
    The basic (step-2) schema lacks this column, whereas the augmented schema
    (step-5) includes it.  This lightweight check is sufficient to guard
    against the exact failure we observed (OperationalError: no such column …).
    """
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(rental_expenses);")
    cols = [row[1] for row in cur.fetchall()]  # row[1] = column name
    return "company_id" in cols and "year_id" in cols and "category_id" in cols


def ensure_augmented_database_present() -> None:
    """Create the augmented DB if it is missing *or* out-of-date."""
    import synthetic_db_generator_augmented as dbgen  # local import to avoid cycle

    rebuild_required = False

    if not os.path.exists(DB_PATH):
        rebuild_required = True
    else:
        try:
            conn = sqlite3.connect(DB_PATH)
            rebuild_required = not is_augmented_schema(conn)
        finally:
            conn.close()

    if rebuild_required:
        # (Re)generate the DB with the full augmented schema.
        dbgen.main(DB_PATH)


# ---------------------------------------------------------------------------
# After we are certain the augmented DB exists, we can safely import the tools
# that rely on that schema.
# ---------------------------------------------------------------------------

ensure_augmented_database_present()

from tools_augmented import (
    list_available_years_for_company,
    list_rental_categories_for_company,
    get_rental_amount,
)

# ---------------------------------------------------------------------------
# Domain-specific constants
# ---------------------------------------------------------------------------
TARGET_COMPANY = "Marathon Oil Corporation"
TARGET_CATEGORY = "contingent rental"
LATEST_YEARS_TO_CONSIDER = 3  # we need the average for three years


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def pick_most_recent_years(all_years: List[int], k: int) -> List[int]:
    """Return the *k* most-recent years from a list of integers."""
    return sorted(all_years, reverse=True)[:k]


def validate_category_exists(company: str, category: str) -> None:
    """Defensive check to make sure the desired category exists for the company."""
    categories = list_rental_categories_for_company(company)
    if category not in categories:
        raise ValueError(
            f"Category {category!r} not found for company {company!r}. Available categories: {categories}"
        )


def compute_average_contingent_rental() -> float:
    """Compute the arithmetic mean of contingent rental over the latest 3 years."""

    # 1. Make sure the category exists for the target company.
    validate_category_exists(TARGET_COMPANY, TARGET_CATEGORY)

    # 2. Determine all fiscal years that have any rental data for the company.
    years_available = list_available_years_for_company(TARGET_COMPANY)
    if not years_available:
        raise RuntimeError("No rental data found for the target company – DB seed error.")

    # 3. Pick the most recent *k* distinct years.
    selected_years = pick_most_recent_years(years_available, LATEST_YEARS_TO_CONSIDER)

    # 4. Gather the contingent-rental amount for each selected year.
    amounts = [
        get_rental_amount(TARGET_COMPANY, TARGET_CATEGORY, yr) for yr in selected_years
    ]

    # 5. Compute and return the mean.
    return sum(amounts) / len(amounts)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str) -> None:
    avg_value = compute_average_contingent_rental()
    answer_str = f"{avg_value:.1f}"

    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the average contingent rental amount using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()
    main(args.output)
