import argparse
from tools import list_years_in_range, get_operating_margin, calculate_average


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # Step 1 – discover which fiscal years fall in the required window (2013-2015).
    years = list_years_in_range(2013, 2015)

    # Step 2 – pull the operating margin for every one of those years.
    margins = [get_operating_margin(y) for y in years]

    # Step 3 – compute the average margin across the period.
    avg_margin = calculate_average(margins)  # returns float rounded to one decimal

    # Step 4 – format the result exactly as requested (e.g., "11.1%").
    answer = f"{avg_margin:.1f}%"

    # Persist the answer so the test harness can read it.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
