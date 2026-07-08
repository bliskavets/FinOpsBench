import argparse

from tools import (
    get_goodwill_amount,
    get_identifiable_intangibles_amount,
    get_total_purchase_consideration_amount,
    sum_amounts,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Execute the deterministic plan to answer the finance question.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Retrieve the individual allocation amounts from the tools.
    # ------------------------------------------------------------------
    goodwill = get_goodwill_amount()
    identifiable_intangibles = get_identifiable_intangibles_amount()
    total_consideration = get_total_purchase_consideration_amount()

    # ------------------------------------------------------------------
    # Step-2: Combine goodwill and intangibles to form the numerator.
    # ------------------------------------------------------------------
    combined = sum_amounts([goodwill, identifiable_intangibles])

    # ------------------------------------------------------------------
    # Step-3: Compute the percentage these assets represent of the total.
    # ------------------------------------------------------------------
    answer = calculate_percentage(combined, total_consideration)

    # ------------------------------------------------------------------
    # Step-4: Persist the answer for downstream evaluation.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
