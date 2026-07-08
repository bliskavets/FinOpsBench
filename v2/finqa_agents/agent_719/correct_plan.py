import argparse
from tools import list_metric_ids, get_metric_value_by_id


def find_highest_dividend_yield(start_year: int = 2016, end_year: int = 2018) -> str:
    """Fetches dividend-yield values for the given year range and returns the highest
    one as a string formatted with three decimals followed by a percent sign.
    """
    # 1. Identify all row-ids for the metric in the requested period.
    metric_ids = list_metric_ids("dividend_yield", start_year, end_year)
    if not metric_ids:
        raise RuntimeError("No dividend_yield rows found in database for the given range.")

    # 2. Retrieve each numeric value using the secondary tool.
    values = [get_metric_value_by_id(mid) for mid in metric_ids]

    # 3. Compute the maximum and format it.
    highest = max(values)
    return f"{highest:.3f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the highest dividend yield for 2016-2018 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = find_highest_dividend_yield()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()