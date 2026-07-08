import argparse
from tools_augmented import (
    list_financial_items,
    list_years_for_item,
    get_financial_amount,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – compute % change in R&D expense 2015→2016"
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Verify that the database actually tracks a company-wide R&D item.
    # ------------------------------------------------------------------
    item_candidates = list_financial_items()
    if "R&D Expense" not in item_candidates:
        raise ValueError("Expected financial item 'R&D Expense' is missing from DB.")

    # ------------------------------------------------------------------
    # 2. Inspect which fiscal years are covered so we know the data exists.
    # ------------------------------------------------------------------
    rd_years = list_years_for_item("R&D Expense")
    if 2015 not in rd_years or 2016 not in rd_years:
        raise ValueError("Database does not contain both 2015 and 2016 R&D data.")

    # ------------------------------------------------------------------
    # 3. Retrieve the exact company-wide R&D expense figures (in millions USD).
    # ------------------------------------------------------------------
    rd_2015 = get_financial_amount("R&D Expense", 2015)
    rd_2016 = get_financial_amount("R&D Expense", 2016)

    # ------------------------------------------------------------------
    # 4. Compute the percentage change from 2015 → 2016.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(rd_2015, rd_2016)

    # ------------------------------------------------------------------
    # 5. Format to single-decimal percentage string (matches reference answer).
    # ------------------------------------------------------------------
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
