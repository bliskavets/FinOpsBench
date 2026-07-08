import argparse
from typing import List

# Import augmented abstraction-layer tools
from tools_augmented import (
    list_revenue_segments,
    list_categories_for_segment,
    list_years_with_data,
    get_category_revenue,
    compute_mean,
)


TARGET_SEGMENT = "investing & lending"
TARGET_CATEGORY = "equity securities"
TARGET_YEARS = [2014, 2013, 2012]  # preserve order mentioned in the question


def sanity_checks():
    """Ensure the expected segment, category and years exist in the DB."""
    # 1. Segment exists
    segments = list_revenue_segments()
    if TARGET_SEGMENT not in segments:
        raise RuntimeError(f"Required segment '{TARGET_SEGMENT}' not present in DB.")

    # 2. Category exists within the segment
    categories = list_categories_for_segment(TARGET_SEGMENT)
    if TARGET_CATEGORY not in categories:
        raise RuntimeError(
            f"Category '{TARGET_CATEGORY}' not found under segment '{TARGET_SEGMENT}'."
        )

    # 3. All target years have data for that segment/category
    years_available = set(list_years_with_data(TARGET_SEGMENT, TARGET_CATEGORY))
    missing_years = [yr for yr in TARGET_YEARS if yr not in years_available]
    if missing_years:
        raise RuntimeError(
            f"Database lacks revenue information for {TARGET_SEGMENT} / {TARGET_CATEGORY} for years: {missing_years}"
        )


def fetch_values() -> List[float]:
    """Retrieve the revenue values (in millions) for the target triplets."""
    vals = [
        get_category_revenue(TARGET_SEGMENT, TARGET_CATEGORY, yr) for yr in TARGET_YEARS
    ]
    return vals


def compute_answer() -> str:
    """Compute the arithmetic mean and format with one decimal place."""
    sanity_checks()
    numbers = fetch_values()
    avg = compute_mean(numbers)
    return f"{avg:.1f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
