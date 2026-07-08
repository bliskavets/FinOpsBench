import argparse

from tools import get_future_min_rental_payment, subtract_values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # --- Step 1: Retrieve individual rental payments for 2008 and 2009 ---
    payment_2008 = get_future_min_rental_payment(2008)
    payment_2009 = get_future_min_rental_payment(2009)

    # --- Step 2: Compute the decrease (2008 amount minus 2009 amount) ---
    decrease = subtract_values(payment_2008, payment_2009)

    # --- Step 3: Persist the result as plain text ---
    with open(args.output, "w") as f:
        f.write(str(decrease))


if __name__ == "__main__":
    main()