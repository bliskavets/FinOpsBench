import argparse
from tools import (
    get_industrial_packaging_sales_2011,
    get_na_industrial_packaging_sales_2011,
    compute_percentage,
)

def main():
    """Derive the requested percentage using the abstraction tools.

    Steps:
      1. Fetch overall Industrial Packaging sales for 2011 (global figure).
      2. Fetch North-American Industrial Packaging sales for 2011.
      3. Compute NA share as a percent of global sales (rounded to nearest integer).
      4. Persist the final answer to the file provided via --output.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # 1. & 2. Retrieve the data via tools (each hits the SQLite DB internally).
    global_sales_2011 = get_industrial_packaging_sales_2011()
    na_sales_2011 = get_na_industrial_packaging_sales_2011()

    # 3. Compute percentage.
    percent = compute_percentage(na_sales_2011, global_sales_2011)
    answer = f"{percent}%"  # The question expects a percent string like "82%".

    # 4. Write out.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
