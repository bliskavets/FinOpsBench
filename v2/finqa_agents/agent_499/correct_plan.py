import argparse

# Import the high-level tools that wrap database access and basic math
from tools import (
    get_non_cash_expense,
    get_total_operating_expense,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the share of non-cash expense in 2014 operating expenses.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    target_year = 2014  # the fiscal year of interest

    # ---------------------------------------------------------------------
    # 1. Retrieve data via abstraction tools (DB access happens under the hood)
    # ---------------------------------------------------------------------
    non_cash_mn = get_non_cash_expense(target_year)          # depreciation, in millions
    total_oper_exp_mn = get_total_operating_expense(target_year)  # total OPEX, in millions

    # ---------------------------------------------------------------------
    # 2. Compute required percentage using the provided helper
    # ---------------------------------------------------------------------
    pct = compute_percentage(non_cash_mn, total_oper_exp_mn)  # returns float e.g. 12.5

    # ---------------------------------------------------------------------
    # 3. Format answer as a human-readable percentage string with one decimal
    # ---------------------------------------------------------------------
    answer_str = f"{pct:.1f}%"  # "12.5%"

    # ---------------------------------------------------------------------
    # 4. Persist the answer to the designated output path
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
