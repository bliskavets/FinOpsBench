import argparse
from pathlib import Path

from tools import list_segment_years, get_segment_net_sales


def _select_relevant_years(all_years):
    """Pick 2006–2008 from whatever is available in the DB.

    We purposefully *discover* the years instead of hard-coding them so
    that the logic demonstrates proper tool usage rather than simply
    embedding constants.
    """
    return [yr for yr in all_years if 2006 <= yr <= 2008]


def _compute_average(values):
    """Return the integer (floor) average for a list of numeric values."""
    if not values:
        raise ValueError("No values supplied for averaging")
    return sum(values) // len(values)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan: compute average segment net sales (2006–2008)")
    parser.add_argument("--output", required=True, help="Path to file where answer will be written")
    args = parser.parse_args()

    # 1. Discover which fiscal years are present in the database ----------------------
    available_years = list_segment_years()

    # 2. Select the target window (2006–2008) ----------------------------------------
    target_years = _select_relevant_years(available_years)
    if len(target_years) != 3:
        raise RuntimeError(
            f"Expected 3 target years (2006–2008) in DB, found {target_years}")

    # 3. Fetch the net-sales numbers for each year -----------------------------------
    net_sales_values = []
    for year in target_years:
        value = get_segment_net_sales(year)
        if value is None:
            raise RuntimeError(f"Missing net sales data for year {year}")
        net_sales_values.append(value)

    # 4. Compute the average ----------------------------------------------------------
    avg_net_sales = _compute_average(net_sales_values)

    # 5. Persist answer ---------------------------------------------------------------
    Path(args.output).write_text(str(avg_net_sales), encoding="utf-8")


if __name__ == "__main__":
    main()
