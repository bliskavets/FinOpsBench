import argparse
from tools_augmented import (
    get_category_code_by_keyword,
    get_expense_change_dollar,
    get_expense_change_percent,
    calculate_prior_year_amount,
)

TARGET_KEYWORD = "occupancy"  # a distinctive word in the description
TARGET_YEAR = 2008             # movement year whose prior year we need


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the category code that relates to the requested costs.
    # ------------------------------------------------------------------
    category_code = get_category_code_by_keyword(TARGET_KEYWORD)
    if category_code is None:
        raise RuntimeError("Could not locate the category code for occupancy / facility / depreciation.")

    # ------------------------------------------------------------------
    # 2) Retrieve the dollar change information for 2008 vs 2007.
    # ------------------------------------------------------------------
    dollar_info = get_expense_change_dollar(category_code, TARGET_YEAR)
    change_mn = dollar_info["change_mn"]
    change_id = int(dollar_info["change_id"])  # re-cast to int for the next call

    # ------------------------------------------------------------------
    # 3) Retrieve the percent change via the change_id.
    # ------------------------------------------------------------------
    change_pct = get_expense_change_percent(change_id)

    # ------------------------------------------------------------------
    # 4) Compute the 2007 (prior year) amount using the helper utility.
    # ------------------------------------------------------------------
    amount_2007 = calculate_prior_year_amount(change_mn, change_pct)

    # The answer should be expressed as an integer number of millions.
    answer_str = str(int(round(amount_2007)))

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
