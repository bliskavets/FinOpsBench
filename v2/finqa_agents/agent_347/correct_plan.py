import argparse

from tools import get_number_of_doors, compute_percentage


def main():
    parser = argparse.ArgumentParser(description="Execute the hand-crafted correct plan that answers the finance scenario question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # --- Step 1: Gather raw numbers via abstracted DB tools ---
    us_canada_doors = get_number_of_doors("united states and canada")
    total_doors = get_number_of_doors("total")

    # --- Step 2: Transform the data into the required business metric ---
    answer = compute_percentage(us_canada_doors, total_doors)

    # --- Step 3: Persist answer for the evaluation harness ---
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
