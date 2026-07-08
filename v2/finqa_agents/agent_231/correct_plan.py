import argparse

from tools import (
    get_sales_billion_usd,
    calculate_percent_decrease,
)

# ---------------------------------------------------------------------------
# Correct plan implementation
# ---------------------------------------------------------------------------
# Logical steps to obtain the answer:
#   1. Retrieve 2008 sales for the target product category via `get_sales_billion_usd`.
#   2. Retrieve 2009 sales for the same category via the same tool.
#   3. Feed the two figures into `calculate_percent_decrease` to compute the
#      rounded percentage decline.
#   4. Persist the answer string (e.g. "21%") to the requested output file.
# ---------------------------------------------------------------------------

CATEGORY = "printing papers and graphic arts supplies and equipment"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1 & 2: fetch the two yearly sales numbers (in billions USD)
    sales_2008 = get_sales_billion_usd(CATEGORY, 2008)
    sales_2009 = get_sales_billion_usd(CATEGORY, 2009)

    # Step 3: compute the percentage decrease
    answer = calculate_percent_decrease(sales_2008, sales_2009)

    # Step 4: write out the result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()