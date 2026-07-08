import argparse
from tools import get_capex_amount


def compute_average(values):
    """Return the integer average of the provided numeric values."""
    return sum(values) // len(values)


def main():
    parser = argparse.ArgumentParser(description="Solve the average CAPEX question using predefined tools.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    # Years of interest
    target_years = [2016, 2015]

    # Retrieve capital expenditure figures via the provided abstraction layer (tools)
    capex_values = [get_capex_amount(year) for year in target_years]

    # Compute the required average
    average_capex = compute_average(capex_values)

    # Persist the answer
    with open(args.output, "w") as fp:
        fp.write(str(average_capex))


if __name__ == "__main__":
    main()