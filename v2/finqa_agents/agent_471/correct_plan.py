import argparse
from tools import get_beginning_balance, get_ending_balance


def compute_total_derivatives_net_change(year: int) -> int:
    """Return the net change (end minus beginning) for total derivatives Level-3.

    Parameters
    ----------
    year : int
        Reporting year (e.g., 2013).

    Returns
    -------
    int
        Net change in millions rounded to the nearest whole number.
    """
    beginning = get_beginning_balance("total_derivatives", year)
    ending = get_ending_balance("total_derivatives", year)
    net_change = ending - beginning
    return int(net_change)


def main():
    parser = argparse.ArgumentParser(description="Compute Level-3 total derivatives net change for a given year.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = compute_total_derivatives_net_change(2013)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()