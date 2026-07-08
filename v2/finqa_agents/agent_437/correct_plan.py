import argparse
from typing import Optional

# Import tools from tools.py (must be in same directory / PYTHONPATH)
from tools import (
    list_available_categories,
    get_collateralized_amount,
    calculate_difference,
)

TARGET_KEYWORDS = (
    "securities", "purchased", "agreements", "resell"
)


def identify_target_category(candidates):
    """Pick the category that corresponds to *securities purchased under agreements to resell*.

    The database might contain additional categories.  We therefore look for a
    candidate whose lower-case string contains **all** words from
    TARGET_KEYWORDS.  If multiple candidates satisfy the criteria we choose the
    first (deterministic order because *list_available_categories* is ordered
    alphabetically).  If none match we raise ``ValueError``.
    """
    for cat in candidates:
        lower = cat.lower()
        if all(word in lower for word in TARGET_KEYWORDS):
            return cat
    raise ValueError("Target category not found in database.")


def fetch_yearly_amounts(category: str, years: list[int], db_path: Optional[str] = None):
    """Return a dictionary mapping each year in *years* to its amount."""
    return {
        year: get_collateralized_amount(category, year, db_path=db_path)
        for year in years
    }


def main():
    parser = argparse.ArgumentParser(
        description="Compute the change (in millions) in securities purchased under agreements to resell between 2011 and 2012 using tools only."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    parser.add_argument(
        "--db_path",
        default="synthetic_finance.db",
        help="Path to the SQLite database (defaults to synthetic_finance.db)",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Discover categories stored in the DB.
    # ---------------------------------------------------------------------
    categories = list_available_categories(db_path=args.db_path)

    # 2. Identify the exact category we need (robust to spelling / spacing).
    target_category = identify_target_category(categories)

    # 3. Obtain the amounts for 2012 and 2011 via the corresponding tool.
    amounts = fetch_yearly_amounts(target_category, [2012, 2011], db_path=args.db_path)

    # 4. Compute the difference (2012 minus 2011) using the arithmetic tool.
    change = calculate_difference(amounts[2012], amounts[2011])

    # 5. Persist the final answer.
    with open(args.output, "w") as fh:
        fh.write(str(change))


if __name__ == "__main__":
    main()
