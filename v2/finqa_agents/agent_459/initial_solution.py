import argparse


def compute_cumulative_return(start_value: float, end_value: float) -> float:
    """Compute cumulative percentage return given starting and ending values."""
    return (end_value - start_value) / start_value * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save the answer")
    args = parser.parse_args()

    # From the table provided in the scenario:
    # A $100 investment on 12/31/2005 in Masco common stock is worth $51.51 on 12/31/2010.
    start_investment = 100.0
    value_2010 = 51.51

    cumulative_return = compute_cumulative_return(start_investment, value_2010)
    # Format to two decimal places followed by a percent sign, e.g., -48.49%
    answer = f"{cumulative_return:.2f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()