import argparse

from tools import lookup_rental_payment, get_total_future_rental_payments


def compute_percentage_next_24_months() -> float:
    """Compute the percent of total payments due in the next two fiscal years."""
    # Amounts (in thousands) for the coming 24-month window
    amount_2011 = lookup_rental_payment("2011")
    amount_2012 = lookup_rental_payment("2012")
    next_24_total = amount_2011 + amount_2012

    # Grand total of all future minimum rental payments (in thousands)
    grand_total = get_total_future_rental_payments()

    # Convert to percentage
    percent = (next_24_total / grand_total) * 100
    # Round to one decimal place as shown in the disclosure (13.4%)
    return round(percent, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute the requested rental-payment percentage.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = f"{compute_percentage_next_24_months()}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
