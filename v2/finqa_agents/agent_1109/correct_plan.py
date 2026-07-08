import argparse
from pathlib import Path
from typing import Optional

# Import the helper tools that were exposed to the agentic layer
from tools import (
    list_available_categories,
    get_amount_for_category,
    calculate_percentage,
)


TARGET_YEAR = 2008
CATEGORY_NUMERATOR_KEYWORDS = {"loans", "held-for-sale"}
CATEGORY_DENOMINATOR_KEYWORDS = {"total", "loans"}


def _pick_category(categories: list[str], expected_keywords: set[str]) -> Optional[str]:
    """Return the first category whose token set is a superset of
    *expected_keywords* (case–insensitive comparison).  If no match is
    found, ``None`` is returned.
    """
    expected = {kw.lower() for kw in expected_keywords}
    for cat in categories:
        tokens = {tok.lower() for tok in cat.replace("/", " ").split()}
        if expected.issubset(tokens):
            return cat
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Derive the requested percentage and write it to --output.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer must be stored.")
    args = parser.parse_args()

    # 1) Discover what line-items exist for the target year so that the code
    #    stays robust against schema changes / noise that might be introduced
    #    in an augmented environment.
    all_categories = list_available_categories(TARGET_YEAR)

    # 2) Identify the exact category labels we need for the computation by
    #    simple keyword matching (case-insensitive).
    numerator_category = _pick_category(all_categories, CATEGORY_NUMERATOR_KEYWORDS)
    denominator_category = _pick_category(all_categories, CATEGORY_DENOMINATOR_KEYWORDS)

    if numerator_category is None or denominator_category is None:
        raise RuntimeError("Required categories could not be located in the database.")

    # 3) Pull the numeric amounts
    numerator_amount = get_amount_for_category(TARGET_YEAR, numerator_category)
    denominator_amount = get_amount_for_category(TARGET_YEAR, denominator_category)

    if numerator_amount is None or denominator_amount is None:
        raise RuntimeError("Amounts for the identified categories are missing in the database.")

    # 4) Compute the percentage using the shared rounding helper so that the
    #    presentation logic is consistent throughout the code base.
    answer = calculate_percentage(numerator_amount, denominator_amount, round_to=2)

    # 5) Persist the answer
    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
