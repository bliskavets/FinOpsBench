import argparse
from tools import (
    list_years_with_revenue,
    get_revenue_for_year,
    calculate_percentage_change,
    format_as_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Solve the revenue percentage-change question using provided tools.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover which years are available so that the plan does not
    #    hard-code them.
    # ------------------------------------------------------------------
    available_years = list_years_with_revenue()
    if 2001 not in available_years or 2002 not in available_years:
        raise RuntimeError("The required years 2001 and 2002 are not present in the database.")

    # ------------------------------------------------------------------
    # 2) Fetch the revenues for 2001 and 2002 via the dedicated tool.
    # ------------------------------------------------------------------
    revenue_2001 = get_revenue_for_year(2001)
    revenue_2002 = get_revenue_for_year(2002)

    # ------------------------------------------------------------------
    # 3) Compute the percentage change between the two periods.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(revenue_2001, revenue_2002)

    # ------------------------------------------------------------------
    # 4) Format the numeric result as a percentage string (e.g., "-54%").
    # ------------------------------------------------------------------
    answer = format_as_percentage(pct_change)

    # ------------------------------------------------------------------
    # 5) Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
