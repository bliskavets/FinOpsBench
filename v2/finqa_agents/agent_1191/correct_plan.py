import argparse
from tools import get_impairment_amount, get_total_impairments


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer string should be written")
    args = parser.parse_args()

    fiscal_year = 2010
    # 1. Retrieve the impairment amount for Deepwater in 2010
    deepwater_amount = get_impairment_amount("Deepwater", fiscal_year)

    # 2. Retrieve the total impairments across all assets in 2010
    total_impairments = get_total_impairments(fiscal_year)

    if total_impairments == 0:
        raise ValueError("Total impairments for 2010 returned 0 – cannot compute percentage.")

    # 3. Compute Deepwater's share as a percentage of the total
    percentage = (deepwater_amount / total_impairments) * 100

    # 4. Round to one decimal place as in the expected answer format
    percentage_rounded = round(percentage, 1)

    answer_str = f"{percentage_rounded}%"

    # 5. Persist the answer to the required output file
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()