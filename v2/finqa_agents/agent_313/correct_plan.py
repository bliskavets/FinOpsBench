import argparse

from tools import (
    fetch_lease_payment_amount,
    fetch_present_value_net_minimum_lease,
)


def compute_percentage(lease_amount_thousands: int, pv_net_thousands: int) -> str:
    """Return formatted percentage with one decimal place and trailing zero if necessary."""
    if pv_net_thousands == 0:
        raise ValueError("Present value of net minimum lease payments cannot be zero.")

    percentage = (lease_amount_thousands / pv_net_thousands) * 100
    # Force one decimal place so 50 becomes 50.0%
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the minimum lease payments in 2022 as a percentage of the present value of net minimum lease payments.")
    parser.add_argument("--output", required=True, help="File where the computed answer will be written.")
    args = parser.parse_args()

    # Step 1: Retrieve the lease payment amount for 2022 (in thousands of dollars)
    lease_2022_thousands = fetch_lease_payment_amount("2022")
    if lease_2022_thousands is None:
        raise RuntimeError("Could not find lease payment amount for the year 2022 in the database.")

    # Step 2: Retrieve the present value of net minimum lease payments (in thousands of dollars)
    pv_net_thousands = fetch_present_value_net_minimum_lease()

    # Step 3: Compute the desired percentage
    answer = compute_percentage(lease_2022_thousands, pv_net_thousands)

    # Step 4: Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
