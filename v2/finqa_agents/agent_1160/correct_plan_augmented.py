import argparse
import math
from tools_augmented import (
    list_all_debt_categories,
    get_debt_amount,
)

# ---------------------------------------------------------------------------
# correct_plan_augmented.py
# ---------------------------------------------------------------------------
# This script represents the *oracle* solution that an ideal agent is expected
# to discover by combining multiple augmented tools.  The computation follows
# these high-level steps:
#   1. Inspect the list of available debt categories to locate the exact name
#      of the category we care about ("Junior Subordinated Debt").  This
#      simulates an agent first orienting itself in the schema.
#   2. Query the amount for 2007 and 2008 using the dedicated abstraction
#      `get_debt_amount`.
#   3. Compute the ratio (2007 ÷ 2008) and truncate — not round — to two
#      decimal places, matching the expected formatting found in the source
#      disclosure ("0.98").
#   4. Persist the answer to the path provided via the --output CLI argument.
# ---------------------------------------------------------------------------

TARGET_CATEGORY_KEYWORD = "junior subordinated debt"  # case-insensitive


def find_exact_category_name() -> str:
    """Locate the exact category label that corresponds to the target keyword.

    The augmented database may contain many categories.  We iterate through
    them once to find the canonical name so that the rest of the script is
    agnostic to letter-case or accidental whitespace differences.
    """
    for name in list_all_debt_categories():
        if name.strip().lower() == TARGET_CATEGORY_KEYWORD:
            return name  # Return the DB's canonical spelling
    raise ValueError("Target debt category not found in database.")


def compute_ratio_2007_to_2008(category_name: str) -> str:
    """Compute the ratio of the 2007 amount to the 2008 amount for the given category."""
    amount_2007 = get_debt_amount(category_name, 2007)
    amount_2008 = get_debt_amount(category_name, 2008)

    if amount_2008 == 0:
        raise ZeroDivisionError("2008 amount is zero; cannot compute ratio.")

    ratio = amount_2007 / amount_2008
    # truncate (floor) to two decimal places
    truncated = math.floor(ratio * 100) / 100
    return f"{truncated:.2f}"


def main(output_path: str):
    category_name = find_exact_category_name()
    answer = compute_ratio_2007_to_2008(category_name)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Oracle solution for the junior subordinated debt ratio question (augmented env)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the final answer string will be stored.",
    )
    args = parser.parse_args()

    main(args.output)