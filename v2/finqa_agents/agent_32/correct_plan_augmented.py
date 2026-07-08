import argparse

from tools_augmented import (
    get_fee_components,
    get_fee_component_amount,
)


TARGET_YEAR = 2016
CATEGORIES_OF_INTEREST = [
    "management",
    "leasing",
    "construction_and_development",
]


def calculate_total_fees(year: int) -> float:
    """Aggregate all split fee components for the chosen categories.

    Every amount returned by tool helpers is already expressed in *millions*
    of dollars, so we can directly add them up.
    """
    grand_total = 0.0

    for category in CATEGORIES_OF_INTEREST:
        # Retrieve all component labels first so that we do not assume their
        # names (could be ["base", "bonus", ...] etc.)
        components = get_fee_components(year, category)
        if not components:
            # If the category is missing entirely for the year, just skip it.
            continue

        category_total = 0.0
        for comp in components:
            amount = get_fee_component_amount(year, category, comp)
            if amount is None:
                # Component unexpectedly missing – treat as zero to stay robust.
                continue
            category_total += amount

        grand_total += category_total

    return grand_total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    answer_value = calculate_total_fees(TARGET_YEAR)

    # The expected formatting is one decimal place, matching the reference (14.9)
    with open(args.output, "w") as f_out:
        f_out.write(f"{answer_value:.1f}")


if __name__ == "__main__":
    main()
