import argparse

from tools import (
    get_top_debt_maturities,
    calculate_percent_higher,
    format_percent,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the percent difference between the two highest long-term debt maturities.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the two largest yearly debt-maturity amounts.
    # ------------------------------------------------------------------
    # The helper returns them ordered from largest to next-largest.
    top_two = get_top_debt_maturities(limit=2)
    if len(top_two) < 2:
        raise RuntimeError("Database does not contain at least two maturity records.")

    (year_big, amt_big), (year_small, amt_small) = top_two

    # ------------------------------------------------------------------
    # 2. Compute how many percent the biggest value exceeds the next one.
    # ------------------------------------------------------------------
    percent_val = calculate_percent_higher(amt_big, amt_small, round_result=True)

    # ------------------------------------------------------------------
    # 3. Produce the human-readable answer.
    # ------------------------------------------------------------------
    answer = format_percent(percent_val)

    # ------------------------------------------------------------------
    # 4. Persist the result for evaluation.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()