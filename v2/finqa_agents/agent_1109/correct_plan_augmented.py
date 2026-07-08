import argparse
from pathlib import Path
from typing import List, Optional

# Public-facing helpers an agent would have access to
from tools_augmented import (
    list_statements,
    list_line_items,
    get_amount,
    calculate_percentage,
)

################################################################################
#                                   CONSTANTS                                  #
################################################################################
TARGET_YEAR = 2008

# We keep the keyword sets – they will be searched **as substrings** to avoid
# issues with hyphenated words such as “held-for-sale”.
STATEMENT_KEYWORDS = {"nonrecurring", "fair", "value", "changes"}
NUMERATOR_KEYWORDS = {"loans", "held", "for", "sale"}  # → loans held-for-sale
DENOMINATOR_KEYWORDS = {"total", "loans"}

################################################################################
#                              HELPER FUNCTIONS                                #
################################################################################

def _match_by_keywords(candidates: List[str], expected_keywords: set[str]) -> Optional[str]:
    """Return the first *candidate* that contains **all** `expected_keywords`
    as *sub-strings* (case-insensitive).  This more permissive check copes with
    symbols like hyphens or slashes that would otherwise break strict
    token-based matching (e.g., **held-for-sale**).
    """
    exp_lower = {kw.lower() for kw in expected_keywords}
    for cand in candidates:
        cand_low = cand.lower()
        if all(kw in cand_low for kw in exp_lower):
            return cand
    return None

################################################################################
#                                   MAIN LOGIC                                 #
################################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the required percentage using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1️⃣  Locate the relevant financial statement
    statement_name = _match_by_keywords(list_statements(), STATEMENT_KEYWORDS)
    if statement_name is None:
        raise RuntimeError("Could not find the non-recurring fair-value statement in the DB.")

    # 2️⃣  Discover line-items contained in that statement
    items = list_line_items(statement_name)  # both recurring & non-recurring

    numerator_item = _match_by_keywords(items, NUMERATOR_KEYWORDS)
    denominator_item = _match_by_keywords(items, DENOMINATOR_KEYWORDS)
    if numerator_item is None or denominator_item is None:
        raise RuntimeError("Required line-items were not found in the statement.")

    # 3️⃣  Retrieve *non-recurring* numeric values for the target year
    numerator = get_amount(TARGET_YEAR, statement_name, numerator_item, recurring=False)
    denominator = get_amount(TARGET_YEAR, statement_name, denominator_item, recurring=False)
    if numerator is None or denominator is None:
        raise RuntimeError("Numeric amounts are missing for the identified items.")

    # 4️⃣  Compute the percentage (ceil-rounded to 2 decimal places)
    answer = calculate_percentage(numerator, denominator, decimals=2)

    # 5️⃣  Persist result
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()