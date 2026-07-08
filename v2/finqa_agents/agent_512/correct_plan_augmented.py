import argparse

from tools_augmented import (
    get_base_percentage,
    get_adjustments,
    sum_numbers,
    compute_percentage_change,
    format_as_percent,
)

CATEGORY_NAME = "state and local income taxes after federal income tax effects"


def effective_percentage(category: str, year: int) -> float:
    """Calculate the *effective* percentage for a category & year.

    This uses multiple primitive tools to create a multi-hop reasoning path:
       1. Fetch the base percentage.
       2. Fetch the list of adjustments.
       3. Sum the adjustments.
       4. Add the sum to the base to obtain the effective percentage.
    """
    base = get_base_percentage(category, year)
    adjustments = get_adjustments(category, year)
    adj_total = sum_numbers(adjustments)
    return base + adj_total


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage decrease of state & local income taxes (after federal effects) from 2002 to 2003 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Compute effective percentages for 2002 and 2003.
    # ------------------------------------------------------------------
    pct_2002 = effective_percentage(CATEGORY_NAME, 2002)
    pct_2003 = effective_percentage(CATEGORY_NAME, 2003)

    # ------------------------------------------------------------------
    # 2. Calculate the year-over-year percentage change (decrease).
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(pct_2002, pct_2003)

    # ------------------------------------------------------------------
    # 3. Format as human-readable percentage string with one decimal place.
    # ------------------------------------------------------------------
    answer = format_as_percent(pct_change, decimals=1)

    # ------------------------------------------------------------------
    # 4. Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()