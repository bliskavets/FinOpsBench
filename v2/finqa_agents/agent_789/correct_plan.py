import argparse
from tools import (
    get_interest_rate,
    compute_difference,
    format_percentage,
)


def main() -> None:  # noqa: D401
    """Compute the change in interest-payable rate using only the provided tools.

    The logic strictly follows a *multi-hop* path:
        1. Retrieve both historical rates (two separate DB look-ups).
        2. Compute their arithmetic difference.
        3. Pretty-format the result for human consumption.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Retrieve the two relevant interest-payable figures
    # ------------------------------------------------------------------
    rate_aug_2012 = get_interest_rate("august 2012")   # 3.32
    rate_dec_2014 = get_interest_rate("december 2014")  # 3.11

    # ------------------------------------------------------------------
    # 2️⃣  Compute the decrease (negative value expected)
    # ------------------------------------------------------------------
    delta = compute_difference(rate_aug_2012, rate_dec_2014)

    # ------------------------------------------------------------------
    # 3️⃣  Convert to the required string format
    # ------------------------------------------------------------------
    answer = format_percentage(delta)

    with open(args.output, "w") as fp:
        fp.write(answer)

    # Also return the answer so that importing modules/tests can use it.
    return answer


if __name__ == "__main__":
    main()
