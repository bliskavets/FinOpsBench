import argparse

from tools_augmented import (
    get_category_id,
    get_period_id,
    get_payment_amount,
    calculate_decrease_amount,
    calculate_percentage_of_value,
)


def main(output_path: str):
    """Derive the percentual decrease in operating-lease future minimum rental
    payments between 2008 and 2009 using the augmented tool set."""

    # ------------------------------------------------------------------
    # 1. Resolve the database surrogate IDs needed to query monetary facts
    # ------------------------------------------------------------------
    operating_cat_id = get_category_id("Operating")
    if operating_cat_id is None:
        raise ValueError("Operating category not found in DB – cannot continue.")

    period_2008_id = get_period_id("2008")
    period_2009_id = get_period_id("2009")
    if period_2008_id is None or period_2009_id is None:
        raise ValueError("Required period label(s) missing from DB.")

    # ------------------------------------------------------------------
    # 2. Retrieve the actual payment amounts (in millions of USD)
    # ------------------------------------------------------------------
    amount_2008 = get_payment_amount(period_2008_id, operating_cat_id)
    amount_2009 = get_payment_amount(period_2009_id, operating_cat_id)
    if amount_2008 is None or amount_2009 is None:
        raise ValueError("Payment data missing for one of the periods.")

    # ------------------------------------------------------------------
    # 3. Compute absolute and percentual decrease
    # ------------------------------------------------------------------
    decrease_abs = calculate_decrease_amount(amount_2008, amount_2009)
    decrease_pct = calculate_percentage_of_value(decrease_abs, amount_2008)

    # ------------------------------------------------------------------
    # 4. Format output (rounded to two decimal places, as per example)
    # ------------------------------------------------------------------
    answer = f"{round(decrease_pct, 2)}%"

    # Persist the result so the testing harness can read it
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()
    main(args.output)