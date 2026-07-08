import argparse
from tools import get_beginning_balance, get_ending_balance

def compute_net_change(year: int) -> int:
    """Compute net change (ending − beginning) for the given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2016).

    Returns
    -------
    int
        Net change in the allowance for doubtful accounts (millions of USD).
    """
    beginning = get_beginning_balance(year)
    ending = get_ending_balance(year)
    return ending - beginning


def main():
    parser = argparse.ArgumentParser(
        description="Calculate net change in the allowance for doubtful accounts for a given year using provided tools"
    )
    parser.add_argument("--year", type=int, default=2016, help="Fiscal year to evaluate (default: 2016)")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    net_change = compute_net_change(args.year)

    # Write the answer as a simple string to the output file
    with open(args.output, "w") as fh:
        fh.write(str(net_change))


if __name__ == "__main__":
    main()