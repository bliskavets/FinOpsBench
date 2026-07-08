import argparse
from tools import (
    get_number_of_options_in_millions,
    get_total_number_of_options_in_millions,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of vested stock-option awards to the total using provided tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Retrieve the core numeric values via the dedicated DB tools
    # ------------------------------------------------------------------
    vested = get_number_of_options_in_millions("vested")
    total = get_total_number_of_options_in_millions()

    # ------------------------------------------------------------------
    # Step 2: Compute the percentage (rounded to the nearest whole percent)
    # ------------------------------------------------------------------
    answer = calculate_percentage(vested, total)

    # ------------------------------------------------------------------
    # Step 3: Persist the answer so that the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
