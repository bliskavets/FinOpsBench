import argparse
from tools import get_adjustments_valuation_allowances, compute_percentage_change


def format_percentage(value: float) -> str:
    """Format a float as a percentage string, removing any unnecessary decimals."""
    # If the value is effectively an integer (e.g. 50.0) show without decimals
    if abs(value - round(value)) < 1e-9:
        return f"{int(round(value))}%"
    # otherwise keep two decimal places
    return f"{value:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step-1: Retrieve values for 2011 and 2012 via the provided tools
    value_2011 = get_adjustments_valuation_allowances(2011)
    value_2012 = get_adjustments_valuation_allowances(2012)

    if value_2011 is None or value_2012 is None:
        raise ValueError("Could not retrieve required values from the database")

    # Step-2: Compute the percentage increase from 2011 to 2012
    pct_change = compute_percentage_change(value_2011, value_2012)

    # Step-3: Format the answer as a percentage string (e.g. "50%")
    answer = format_percentage(pct_change)

    # Step-4: Persist the answer so the autograder can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
