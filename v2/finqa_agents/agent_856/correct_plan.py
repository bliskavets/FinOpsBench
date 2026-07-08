import argparse
from typing import List

# Import the high-level helper tools created in step 3
import tools


def _infer_start_end_years(years: List[int]):
    """Given a list of *years* decide which are the start and end year.

    The business question is about the net-revenue change from 2015 to 2016.
    We therefore pick the minimum year as *start* and the maximum as *end* so
    the logic stays generic even if more years are added later on.
    """
    if len(years) < 2:
        raise ValueError("Need at least two distinct years to compute a change.")
    years_sorted = sorted(years)
    return years_sorted[0], years_sorted[-1]


def compute_retail_price_portion() -> str:
    """Return the portion of the net-revenue change attributable to the
    *retail electric price* variance, formatted as a percentage string
    with one decimal place (e.g. "82.6%").
    """

    # 1. Discover which years are available in the DB
    years = tools.list_available_years()
    start_year, end_year = _infer_start_end_years(years)

    # 2. Compute the total net-revenue change between the two years
    net_change = tools.compute_net_revenue_change(start_year, end_year)
    if net_change == 0:
        raise ValueError("Net-revenue change is zero; cannot compute proportion.")

    # 3. Fetch the variance amount for the specific driver we care about
    retail_variance = tools.get_variance_amount("retail electric price")

    # 4. Calculate the percentage contribution
    portion_pct = retail_variance / net_change * 100.0

    # 5. Format with one decimal place followed by the percent sign
    return f"{portion_pct:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan for the Entergy net-revenue question.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    answer = compute_retail_price_portion()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
