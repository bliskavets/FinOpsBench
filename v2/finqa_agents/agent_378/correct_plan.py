import argparse

from tools import (
    get_coupon_rate_for_year,
    get_effective_borrowing_rate_after_swaps,
)

def compute_difference(year: int) -> str:
    """Compute the percentage‐point difference between the coupon rate and the
    effective borrowing rate *after swaps* for a given year.

    Parameters
    ----------
    year : int
        Calendar year to examine.

    Returns
    -------
    str
        The formatted difference (e.g. "1.9%") rounded to one decimal place.
    """
    coupon_rate = get_coupon_rate_for_year(year)
    effective_rate = get_effective_borrowing_rate_after_swaps(year)

    # Difference attributable to swaps
    diff = coupon_rate - effective_rate
    return f"{diff:.1f}%"


def main(output_path: str):
    # The question explicitly asks for the 2015 figure.
    answer = compute_difference(2015)

    # Persist the result so the testing harness can read it.
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Determine the change in Morgan Stanley's borrowing rate due to swaps for 2015."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
