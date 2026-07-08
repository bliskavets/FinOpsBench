import argparse

# Import helper tools from the augmented toolkit
from tools_augmented import (
    list_account_ids_by_category,
    sum_balances_for_account_ids,
)


TARGET_CATEGORY = "interest_penalty_liability"
TARGET_YEAR = 2017  # The year we are asked about


def format_answer(value: float) -> str:
    """Return a cleaned string representation of *value*.

    The evaluation harness expects the plain number without any units or
    thousand-separators.  When the value is mathematically an integer (e.g.
    0.0 or 3.0) we emit it as an int to avoid the trailing ".0".
    """
    return str(int(value)) if value.is_integer() else str(value)


def main():
    parser = argparse.ArgumentParser(
        description="Compute liability for interest & penalties as of Dec 31, 2017 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Identify all accounts that track interest & penalties.
    # ------------------------------------------------------------------
    ip_account_ids = list_account_ids_by_category(TARGET_CATEGORY)

    # ------------------------------------------------------------------
    # Step 2: Sum their year-end balances for 2017.
    # ------------------------------------------------------------------
    total_liability_2017 = sum_balances_for_account_ids(ip_account_ids, TARGET_YEAR)

    # ------------------------------------------------------------------
    # Step 3: Convert to the required string format and persist.
    # ------------------------------------------------------------------
    answer_str = format_answer(total_liability_2017)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
