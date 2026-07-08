import argparse

# Augmented tool-set (operates on the more complex DB)
from tools_augmented import (
    get_receipt_amount,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage of total future minimum rental receipts "
            "that are due in 2004 using the augmented synthetic DB."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Fetch authoritative figures from the *core* category only
    # ------------------------------------------------------------------
    amount_2004 = get_receipt_amount("2004", "core")
    total_amount = get_receipt_amount("total", "core")

    # ------------------------------------------------------------------
    # STEP 2 – Express the 2004 amount as a percentage of the total
    # ------------------------------------------------------------------
    answer = calculate_percentage(amount_2004, total_amount, decimals=1)

    # Persist answer for the evaluation harness
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
