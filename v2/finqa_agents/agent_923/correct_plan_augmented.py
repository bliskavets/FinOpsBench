import argparse
from pathlib import Path
from typing import List

# Import the augmented toolset -------------------------------------------------
from tools_augmented import (
    list_receivable_categories,
    list_vendors_for_category,
    get_vendor_receivable_amount,
    aggregate_amounts,
    calculate_difference,
)

# -----------------------------------------------------------------------------
# Constants describing the two statement dates we need to compare
# -----------------------------------------------------------------------------
NEWER_DATE = "2005-09-24"  # 24-Sep-2005
OLDER_DATE = "2004-09-25"  # 25-Sep-2004
TARGET_CATEGORY = "ComponentSale"  # The category that maps to the narrative text


# -----------------------------------------------------------------------------
# Helper routines --------------------------------------------------------------
# -----------------------------------------------------------------------------

def _discover_relevant_vendors(category: str) -> List[str]:
    """Return the subset of vendors that **actually have** receivable entries
    in *both* of the target dates for the chosen category.  Filtering vendors
    this way shields us from noisy rows intentionally sprinkled into the
    database that exist on only one of the two dates.
    """
    all_vendors = list_vendors_for_category(category)
    relevant: List[str] = []

    for vendor in all_vendors:
        # We try to fetch the amount for each of the two dates.  If either
        # lookup fails, the vendor is deemed irrelevant for our comparison.
        try:
            _ = get_vendor_receivable_amount(vendor, category, NEWER_DATE)
            _ = get_vendor_receivable_amount(vendor, category, OLDER_DATE)
        except ValueError:
            # Ignore partial-data vendors introduced as noise.
            continue
        else:
            relevant.append(vendor)

    return relevant


def _sum_receivables(vendors: List[str], category: str, date: str) -> int:
    """Aggregate the receivables across the provided vendor list for the given
    category and date using the arithmetic helper from the toolset.
    """
    amounts = [get_vendor_receivable_amount(v, category, date) for v in vendors]
    return aggregate_amounts(amounts)


# -----------------------------------------------------------------------------
# Main business logic ----------------------------------------------------------
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the change in non-trade receivables between Sep-24-2005 and Sep-25-2004 (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # (1) Sanity-check that the receivable category we expect actually exists.
    categories = list_receivable_categories()
    if TARGET_CATEGORY not in categories:
        raise RuntimeError(f"Expected category '{TARGET_CATEGORY}' not found in DB (categories={categories})")

    # (2) Discover vendors that possess entries on **both** dates (filters noise).
    core_vendors = _discover_relevant_vendors(TARGET_CATEGORY)
    if not core_vendors:
        raise RuntimeError("Could not locate any vendor with data on both report dates – database corrupt?")

    # (3) Aggregate receivable amounts for each date across the core vendor set.
    amount_newer = _sum_receivables(core_vendors, TARGET_CATEGORY, NEWER_DATE)
    amount_older = _sum_receivables(core_vendors, TARGET_CATEGORY, OLDER_DATE)

    # (4) Compute the required delta (expressed in millions of USD).
    change_millions = calculate_difference(amount_newer, amount_older)

    # (5) Persist the answer.
    Path(args.output).write_text(str(change_millions))


if __name__ == "__main__":
    main()
