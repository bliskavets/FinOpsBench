import argparse
from tools import (
    get_asset_management_revenue,
    calculate_percentage_change,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step 1 – fetch the two datapoints we need via the provided tools
    rev_2009 = get_asset_management_revenue(2009)
    rev_2008 = get_asset_management_revenue(2008)

    # Step 2 – compute the percentage change using the helper-tool
    pct_change = calculate_percentage_change(new_value=rev_2009, old_value=rev_2008)

    # Step 3 – format the answer (spec calls for one-decimal percentage)
    answer = f"{round(pct_change, 1)}%"

    # Step 4 – persist the answer where the harness expects it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
