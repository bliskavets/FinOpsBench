import argparse
from tools import get_purchase_allocation_amount, get_total_purchase_allocation_amount


def main(output_path: str):
    """Derive the requested percentage using the provided abstracted tools.

    Steps:
    1. Pull the amount for the line item "identifiable intangibles assets acquired".
    2. Pull the overall total purchase allocation amount.
    3. Compute the percentage (nearest whole number as in the reference answer).
    4. Persist the result to the requested output path.
    """

    # 1. fetch required numbers (in thousands, but the ratio is unit-independent)
    intangibles_amount = get_purchase_allocation_amount(
        "identifiable intangibles assets acquired"
    )
    total_allocation = get_total_purchase_allocation_amount()

    # 2. compute percentage rounded to the nearest integer
    percentage = round((intangibles_amount / total_allocation) * 100)

    answer = f"{int(percentage)}%"  # convert to int then str with percent sign

    # 3. write answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
