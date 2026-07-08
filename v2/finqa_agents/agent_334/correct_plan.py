import argparse

# Import the abstractions created in tools.py
from tools import (
    fetch_sensitivity_amount,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage of the 10% sensitivity amount that is equity-related for 2013."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the raw numbers (in millions) for 2013.
    # ------------------------------------------------------------------
    equity_amount_2013 = fetch_sensitivity_amount("equity", 2013)
    total_amount_2013 = fetch_sensitivity_amount("total", 2013)

    # ------------------------------------------------------------------
    # 2. Convert to a percentage and round to the nearest integer.
    # ------------------------------------------------------------------
    answer = compute_percentage(equity_amount_2013, total_amount_2013)

    # ------------------------------------------------------------------
    # 3. Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
