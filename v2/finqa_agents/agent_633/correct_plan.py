import argparse
from tools import get_geographic_revenue, compute_percentage

def main():
    # Step 1: Retrieve 2011 revenues for North America and Total
    na_rev_2011 = get_geographic_revenue("North America", 2011)
    total_rev_2011 = get_geographic_revenue("Total Net Revenues", 2011)

    # Step 2: Compute the percentage of North America to Total Net Revenues
    percent = compute_percentage(na_rev_2011, total_rev_2011, decimals=1)

    # Step 3: Produce the formatted answer string
    answer = f"{percent}%"

    # CLI I/O handling
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
