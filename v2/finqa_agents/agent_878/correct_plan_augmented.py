import argparse
from tools_augmented import (
    list_expense_categories,
    get_recent_years_for_category,
    get_yearly_expense,
    calculate_average,
    round_to_nearest_25,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 3-year average advertising costs (rounded to nearest 25)."
    )
    parser.add_argument("--output", required=True, help="File path to store answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Make sure the required category actually exists (sanity / demo)
    # ------------------------------------------------------------------
    categories = list_expense_categories()
    if "Advertising Costs" not in categories:
        raise RuntimeError("The expected expense category 'Advertising Costs' is missing from DB.")

    # ------------------------------------------------------------------
    # 2️⃣  Fetch the three most-recent fiscal years for that category.
    # ------------------------------------------------------------------
    recent_years = get_recent_years_for_category("Advertising Costs", limit=3)
    # Example → [2015, 2014, 2013]

    # ------------------------------------------------------------------
    # 3️⃣  Pull the yearly totals for each of those years.
    # ------------------------------------------------------------------
    yearly_totals = [get_yearly_expense("Advertising Costs", yr) for yr in recent_years]

    # ------------------------------------------------------------------
    # 4️⃣  Compute the arithmetic mean and round per company convention.
    # ------------------------------------------------------------------
    avg_raw = calculate_average(yearly_totals)
    avg_rounded = round_to_nearest_25(avg_raw)

    # ------------------------------------------------------------------
    # 5️⃣  Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(avg_rounded))


if __name__ == "__main__":
    main()
