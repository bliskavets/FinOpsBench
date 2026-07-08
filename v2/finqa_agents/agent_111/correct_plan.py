import argparse
from tools import (
    get_average_total_short_duration_advance,
    compute_growth_rate,
)


def main(output_path: str):
    """Compute and persist the requested growth rate.

    The task: "What is the growth rate of the average total short-duration
    advances from 2012 to 2013?"

    We retrieve the 2012 and 2013 values via the helper tool that abstracts
    access to the underlying SQLite database, then compute the percentage
    growth with the dedicated utility.  Finally, we format the result with one
    decimal place followed by a percent sign.
    """

    # 1. Fetch required numeric data for the two years.
    val_2012 = get_average_total_short_duration_advance(2012)
    val_2013 = get_average_total_short_duration_advance(2013)

    # 2. Compute the growth rate.
    growth_pct = compute_growth_rate(val_2012, val_2013)

    # 3. Format as a percentage string (one decimal place).
    answer = f"{growth_pct:.1f}%"

    # 4. Persist answer to the designated file.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan – compute growth rate for average total short-duration advances.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
