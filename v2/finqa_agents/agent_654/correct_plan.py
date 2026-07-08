import argparse
from tools import get_doors_by_location, get_total_wholesale_doors


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of wholesale doors located in the United States and Canada.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    # Step 1: fetch the number of doors specifically for the United States and Canada
    us_ca_doors = get_doors_by_location("united states and canada")

    # Step 2: fetch the total number of doors across all geographies
    total_doors = get_total_wholesale_doors()

    # Step 3: compute the percentage and round to the nearest whole number
    percentage = round((us_ca_doors / total_doors) * 100)
    answer = f"{percentage}%"

    # Step 4: output the result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
