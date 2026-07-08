import argparse
from tools import get_hedge_value_millions, sum_numbers, percentage


def main(output_path: str):
    # Step 1: pull the two hedge figures for 2013
    hedges_loans = get_hedge_value_millions(2013, "hedges of loans and lending-related commitments")
    cva_hedges = get_hedge_value_millions(2013, "cva and hedges of cva")

    # Step 2: compute the total hedge result for the two categories
    total_hedges = sum_numbers([hedges_loans, cva_hedges])

    # Step 3: calculate what percent of the total is represented by the CVA-related hedges
    pct = percentage(cva_hedges, total_hedges)  # uses absolute values by default

    # Step 4: round to nearest whole percent and format
    answer = f"{int(round(pct))}%"

    # Write the answer so the evaluator can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the percentage of CVA & hedges of CVA in 2013.")
    parser.add_argument("--output", required=True, help="Path to output file containing the answer.")
    args = parser.parse_args()
    main(args.output)
