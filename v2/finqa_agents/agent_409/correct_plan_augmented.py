import argparse
from tools_augmented import (
    list_all_categories,
    search_categories_by_keyword,
    get_available_years_for_category,
    sum_metric_values,
)


TARGET_KEYWORDS = ["asset", "allocation", "balanced"]
TARGET_YEAR = 2015
METRICS_NEEDED = ["market_change", "fx_impact"]


def identify_precise_category() -> str:
    """Use keyword-based filtering followed by exact matching to discover the
    canonical category name for the question.  This represents an additional
    hop compared to hard-coding the string.
    """
    # Start with the full universe
    candidates = set(list_all_categories())

    # Narrow down iteratively by applying each keyword as a filter
    for kw in TARGET_KEYWORDS:
        hits = set(search_categories_by_keyword(kw))
        candidates &= hits
        if not candidates:
            raise ValueError("No category matches all target keywords so far. Failed on keyword: %s" % kw)

    # After all keywords we expect exactly one match
    if len(candidates) != 1:
        raise ValueError(f"Ambiguous category resolution – matches: {candidates}")

    return candidates.pop()


def select_year(category: str) -> int:
    """Ensure the requested year exists for the given category. Another hop."""
    available_years = get_available_years_for_category(category)
    if TARGET_YEAR not in available_years:
        raise ValueError(f"Year {TARGET_YEAR} not available for category '{category}'.")
    return TARGET_YEAR


def compute_effect(category: str, year: int) -> int:
    """Absolute value of sum(market_change, fx_impact)."""
    total_delta = sum_metric_values(category, year, METRICS_NEEDED)
    return abs(total_delta)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Discover the exact category using layered keyword search
    category_name = identify_precise_category()

    # Step 2: Verify the target year is present
    year = select_year(category_name)

    # Step 3: Perform the arithmetic using the high-level composition helper
    answer = compute_effect(category_name, year)

    # Write the answer
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
