import argparse
from tools_augmented import (
    list_years_with_quarterly_data,
    get_total_net_sales,
    get_total_operating_profit,
    compute_operating_margin,
    calculate_average,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify which fiscal years (within 2013-2015) have quarterly
    #    data for the Aeronautics business segment.
    # ------------------------------------------------------------------
    years = list_years_with_quarterly_data("Aeronautics", 2013, 2015)

    if not years:
        raise RuntimeError("No quarterly data found for Aeronautics between 2013 and 2015.")

    # ------------------------------------------------------------------
    # 2. For every year aggregate quarterly numbers → annual totals.
    #    Then compute the operating margin for that year.
    # ------------------------------------------------------------------
    yearly_margins = []
    for yr in years:
        total_sales = get_total_net_sales("Aeronautics", yr)
        total_op   = get_total_operating_profit("Aeronautics", yr)
        margin     = compute_operating_margin(total_sales, total_op)
        yearly_margins.append(margin)

    # ------------------------------------------------------------------
    # 3. Compute the arithmetic mean of the yearly margins (one-decimal).
    # ------------------------------------------------------------------
    avg_margin = calculate_average(yearly_margins)

    # ------------------------------------------------------------------
    # 4. Format exactly as expected (e.g. "11.1%") and persist.
    # ------------------------------------------------------------------
    answer = f"{avg_margin:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
