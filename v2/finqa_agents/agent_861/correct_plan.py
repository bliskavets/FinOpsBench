import argparse

from tools import get_basic_average_shares, get_diluted_average_shares


def compute_percent_change(year: int = 2008) -> str:
    """Compute the percent change between diluted and basic average shares outstanding."""
    basic = get_basic_average_shares(year)
    diluted = get_diluted_average_shares(year)

    if basic == 0:
        raise ZeroDivisionError("Basic shares outstanding is zero, cannot compute percent change.")

    percent_change = (diluted - basic) / basic * 100
    return f"{percent_change:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percent change of average shares outstanding including dilution for 2008")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_percent_change(2008)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()