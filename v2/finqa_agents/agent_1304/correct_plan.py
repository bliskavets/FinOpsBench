import argparse

from tools import (
    get_capital_ratio,
    compute_difference,
    format_percentage,
)

def generate_answer() -> str:
    """Derive the change in Tier 1 capital ratio between 2008 and 2009.

    Steps:
    1. Fetch 2009 Tier 1 capital ratio from the synthetic DB using the
       high-level abstraction `get_capital_ratio`.
    2. Fetch 2008 Tier 1 capital ratio the same way.
    3. Compute the arithmetic difference (2009 – 2008) with the helper
       `compute_difference`.
    4. Convert the numeric change into the textual percent style used in the
       source document with `format_percentage`.
    """
    ratio_2009 = get_capital_ratio(2009, "tier_1_capital")
    ratio_2008 = get_capital_ratio(2008, "tier_1_capital")

    change_value = compute_difference(ratio_2009, ratio_2008)

    return format_percentage(change_value)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = generate_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
