import argparse
from typing import List

# Import the *augmented* tool-set (normalised DB, extra distraction tables, etc.)
from tools_augmented import (
    list_employee_categories,
    list_divisions,
    get_headcounts_for_category,
    get_division_total,
)

###############################################################################
# Helper functions                                                            #
###############################################################################

def _locate_passenger_service_category(categories: List[str]) -> str:
    """Return the exact DB value for the *passenger service personnel* category.

    Depending on how the synthetic DB was populated, the capitalisation or
    leading / trailing whitespace of the label may vary (especially when the
    DB file from a previous step is accidentally re-used).  To be robust we do
    a **token-based** match that merely requires the words *passenger* **and**
    *service* to be present in the category name – this guards against subtle
    formatting glitches that previously caused the plan to fail.
    """
    TARGET_TOKENS = {"passenger", "service"}

    for cat in categories:
        tokens = set(cat.lower().split())
        if TARGET_TOKENS.issubset(tokens):
            return cat  # ← exact spelling as stored in the DB

    # If we reach this point something is seriously wrong with the DB state.
    raise RuntimeError("Passenger service personnel category not found in DB – check DB contents.")


def _aggregate_headcount_for_category(category: str) -> int:
    """Sum head-counts across *all* divisions for the specified *category*."""
    counts = get_headcounts_for_category(category)  # [(division, headcount), …]
    return sum(hc for _div, hc in counts)


def _compute_grand_total() -> int:
    """Return the overall employee total (noise categories excluded)."""
    divisions = list_divisions()
    return sum(get_division_total(div, include_noise=False) for div in divisions)


def compute_percentage() -> str:
    """High-level orchestrator that chains the augmented tools to solve the task."""
    # 1️⃣  Discover all *official* categories (noise filtered out by default)
    categories = list_employee_categories()  # include_noise=False per default

    # 2️⃣  Identify the passenger-service category in a robust manner
    psp_category = _locate_passenger_service_category(categories)

    # 3️⃣  Sum its head-count across divisions
    psp_total = _aggregate_headcount_for_category(psp_category)

    # 4️⃣  Derive the grand total of all employees (noise excluded)
    grand_total = _compute_grand_total()

    # 5️⃣  Compute and return the percentage (rounded to nearest whole number)
    percentage = round(psp_total / grand_total * 100)
    return f"{percentage}%"

###############################################################################
# CLI wrapper                                                                  #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the *correct plan* (augmented edition).")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
