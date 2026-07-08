import argparse

from tools import (
    get_total_contractual_obligations,
    get_total_amount_for_category,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute what percent of total contractual obligations is due to purchase obligations."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the computed answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch the figure for *total* contractual obligations.
    # ------------------------------------------------------------------
    total_obligations = get_total_contractual_obligations()  # e.g. 6624 (millions)

    # ------------------------------------------------------------------
    # 2. Fetch the figure for the specific category "purchase_obligations".
    # ------------------------------------------------------------------
    purchase_obligations = get_total_amount_for_category("purchase_obligations")  # 746 (millions)

    if purchase_obligations is None:
        raise RuntimeError("Category 'purchase_obligations' not found in database; cannot proceed.")

    # ------------------------------------------------------------------
    # 3. Compute the percentage share (purchase / total), rounded to the
    #    nearest whole percent as is typical in narrative disclosures.
    # ------------------------------------------------------------------
    percentage = round((purchase_obligations / total_obligations) * 100)

    answer = f"{percentage}%"  # Format exactly as expected, e.g. "11%"

    # ------------------------------------------------------------------
    # 4. Persist the answer so the evaluation harness can find it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
