import argparse
from statistics import mean

# Import the two tools that are sufficient to solve the task
from tools import list_available_years, get_cash_conversion_cycle


def compute_average_cash_conversion_cycle() -> float:
    """Use the abstracted tools to fetch the data and compute the three-year average."""
    years = list_available_years()  # Tool 1: discover which years are available

    # Retrieve the metric for each year using Tool 2
    cycles = [get_cash_conversion_cycle(yr) for yr in years]

    # Calculate the arithmetic average
    avg_value = mean(cycles)

    # The expected precision in the reference answer is one decimal place
    return round(avg_value, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the average cash conversion cycle for the three-year period by chaining tool calls.")
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    answer = compute_average_cash_conversion_cycle()

    # Persist the answer as plain text so it can be compared later
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
