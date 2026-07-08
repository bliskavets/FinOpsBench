import argparse

# Import the higher-level abstractions that operate on the augmented DB
from tools_augmented import (
    list_payment_categories,
    get_payment_amount,
    calculate_absolute_difference,
)


CATEGORY_NAME = "deferred acquisition payments"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Make sure the required category exists (demonstrates use of a
    #    lookup tool and adds an extra reasoning hop).
    # ------------------------------------------------------------------
    categories = list_payment_categories()
    if CATEGORY_NAME not in categories:
        raise ValueError(f"Required category '{CATEGORY_NAME}' not found in DB.")

    # ------------------------------------------------------------------
    # 2) Fetch the aggregated figures for 2019 and 2020 using a dedicated
    #    data-access tool.
    # ------------------------------------------------------------------
    amount_2019 = get_payment_amount(CATEGORY_NAME, 2019)
    amount_2020 = get_payment_amount(CATEGORY_NAME, 2020)

    # ------------------------------------------------------------------
    # 3) Compute the absolute change via the helper arithmetic tool.
    # ------------------------------------------------------------------
    change = calculate_absolute_difference(amount_2019, amount_2020)

    # ------------------------------------------------------------------
    # 4) Persist the result in the requested output file as plain text.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        # Ensure a clean string representation (e.g. "45.7")
        fp.write(f"{change}")


if __name__ == "__main__":
    main()