import argparse
from tools import (
    get_recent_advertising_years,
    get_advertising_cost,
    calculate_average,
    round_to_nearest_25,
)


def main():
    parser = argparse.ArgumentParser(description="Compute average advertising cost (in millions) for the 3-year period and save it.")
    parser.add_argument("--output", required=True, help="Path to store the computed answer")
    args = parser.parse_args()

    # 1️⃣  Identify the three most recent years that have advertising-cost data.
    years = get_recent_advertising_years(limit=3)  # e.g. [2015, 2014, 2013]

    # 2️⃣  Fetch the cost for each of those years.
    costs = [get_advertising_cost(yr) for yr in years]

    # 3️⃣  Compute the arithmetic mean.
    avg_raw = calculate_average(costs)

    # 4️⃣  Round to the nearest multiple of 25 (as required by the disclosure’s convention).
    avg_rounded = round_to_nearest_25(avg_raw)

    # 5️⃣  Persist the answer as a plain string.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(avg_rounded))


if __name__ == "__main__":
    main()
