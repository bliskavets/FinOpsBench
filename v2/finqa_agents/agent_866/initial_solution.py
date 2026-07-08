import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of multi-asset value represented by asset allocation and balanced in 2014.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Values (in millions) extracted from the provided table for Dec-31-2014
    # Row: asset allocation and balanced --> 183,032
    # Row: multi-asset (total)          --> 377,837
    asset_allocation_2014 = 183_032
    multi_asset_total_2014 = 377_837

    # Compute the percentage
    percentage = (asset_allocation_2014 / multi_asset_total_2014) * 100

    # Format to two decimal places followed by "%" as shown in the expected answer
    answer = f"{percentage:.2f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()