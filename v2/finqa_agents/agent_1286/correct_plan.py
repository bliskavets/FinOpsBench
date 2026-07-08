import argparse
from tools import (
    get_specialty_segment_sales,
    get_chemical_segment_sales,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step-1: fetch the required raw numbers via tools
    total_specialty_sales_2004 = get_specialty_segment_sales(2004)
    chemical_sales_2004 = get_chemical_segment_sales(2004)

    # Step-2: compute the contribution percentage
    answer = calculate_percentage(chemical_sales_2004, total_specialty_sales_2004)

    # Step-3: write out the final answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()