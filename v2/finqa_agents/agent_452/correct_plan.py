import argparse
from pathlib import Path

from tools import (
    get_total_unrecognized_cost,
    get_weighted_avg_remaining_life,
    compute_one_year_recognition,
)

def main():
    parser = argparse.ArgumentParser(description="Compute expected RSU cost recognised in the next year.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Step 1: Identify the relevant reporting date for the question
    as_of_date = "2017-12-31"  # fixed per question wording

    # Step 2: Fetch the necessary inputs via the provided tools
    total_unrecognized = get_total_unrecognized_cost(as_of_date)
    remaining_life = get_weighted_avg_remaining_life(as_of_date)

    # Step 3: Compute one-year recognition amount (straight-line assumption)
    one_year_amount = compute_one_year_recognition(total_unrecognized, remaining_life)

    # Step 4: The expected answer format is an integer in millions (e.g., "4")
    answer = str(round(one_year_amount))

    # Persist the result so the evaluation script can read it
    Path(args.output).write_text(answer)

if __name__ == "__main__":
    main()
