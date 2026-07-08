import argparse

# Import the public tool-functions that an agent would also have access to.
from tools import (
    get_total_future_minimum_lease_payment,
    get_interest_component_of_lease_payments,
    compute_percentage,
)


def main():
    """Compute the share (in %) of interest within total future lease payments.

    The logic intentionally mirrors a multi-step tool workflow an agent could
    follow:
        1. Fetch the *total* future minimum lease payments.
        2. Fetch the *interest* component of those payments.
        3. Use a generic percentage helper to combine the two numbers.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where answer will be written")
    args = parser.parse_args()

    # --- Step 1: obtain primitive data via tools --------------------------------
    total_payment_thousands = get_total_future_minimum_lease_payment()
    interest_payment_thousands = get_interest_component_of_lease_payments()

    # --- Step 2: compute the percentage using another (generic) tool ------------
    answer_str = compute_percentage(
        part=interest_payment_thousands,
        whole=total_payment_thousands,
        precision=1,  # one decimal place as in reference answer (e.g. "44.4%")
    )

    # --- Final: persist the answer ---------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
