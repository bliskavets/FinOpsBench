import argparse
from tools import (
    get_risk_free_rate_range,
    compute_average_rate,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Determine the average 2018 risk-free rate by leveraging the available tools."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # ----- STEP 1: obtain the 2018 risk-free rate range -----
    min_rate, max_rate = get_risk_free_rate_range(2018)

    # ----- STEP 2: compute the arithmetic mean of the endpoints -----
    avg_rate = compute_average_rate(min_rate, max_rate)

    # ----- STEP 3: format the result as a clean percentage string -----
    answer = format_percentage(avg_rate, digits=3)

    # Write the answer so the evaluation script can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
