import argparse

from tools_augmented import (
    list_non_cash_categories,
    sum_expenses_for_categories,
    get_total_operating_expense,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the share of non-cash expense in total operating expenses for 2014 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    target_year = 2014

    # ------------------------------------------------------------------
    # 1. Discover which expense categories are considered non-cash.
    # ------------------------------------------------------------------
    non_cash_cats = list_non_cash_categories()  # e.g. ["depreciation"]

    # ------------------------------------------------------------------
    # 2. Aggregate the non-cash expenses for the year of interest.
    #    We purposely use the helper that sums several categories to force
    #    at least two tool hops (discover + aggregate).
    # ------------------------------------------------------------------
    non_cash_total_mn = sum_expenses_for_categories(non_cash_cats, target_year)

    # ------------------------------------------------------------------
    # 3. Fetch total operating expenses for the same year.
    # ------------------------------------------------------------------
    total_oper_exp_mn = get_total_operating_expense(target_year)

    # ------------------------------------------------------------------
    # 4. Compute the percentage share.
    # ------------------------------------------------------------------
    pct_value = compute_percentage(non_cash_total_mn, total_oper_exp_mn)  # e.g. 12.5

    # ------------------------------------------------------------------
    # 5. Format as a percentage string with one decimal place.
    # ------------------------------------------------------------------
    answer = f"{pct_value:.1f}%"  # "12.5%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
