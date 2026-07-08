import argparse
from tools import (
    get_non_vested_shares,
    calculate_percentage_change,
    format_as_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be saved")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Gather the two quantities needed for the comparison
    # ------------------------------------------------------------------
    year = 2013
    shares_begin = get_non_vested_shares(year, "beginning")
    shares_end = get_non_vested_shares(year, "end")

    # ------------------------------------------------------------------
    # 2) Compute the percentage change & format it as required
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(shares_begin, shares_end)
    answer = format_as_percentage(pct_change, round_to=0)

    # ------------------------------------------------------------------
    # 3) Persist the result so the evaluation script can read it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
