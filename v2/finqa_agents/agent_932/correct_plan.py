import argparse
from tools import get_long_term_debt_carrying_value, compute_percentage_difference

def main(output_file: str):
    """Obtain required data via tools and derive the final answer."""

    # Step 1: retrieve the carrying values for both years using the abstraction tools
    carrying_2012 = get_long_term_debt_carrying_value(2012)
    carrying_2011 = get_long_term_debt_carrying_value(2011)

    # Step 2: compute the percentage difference utilising the provided math helper
    pct_diff = compute_percentage_difference(carrying_2012, carrying_2011)

    # Step 3: format the answer to two‐decimal precision followed by a percent sign
    answer = f"{pct_diff:.2f}%"

    # Persist the answer where the evaluation harness expects it
    with open(output_file, "w") as f:
        f.write(answer)

    return answer  # returned for interactive / debugging runs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute correct answer using available tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    main(args.output)
