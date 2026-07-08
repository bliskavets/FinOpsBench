import argparse

from tools import (
    get_total_future_minimum_rental_payments,
    get_future_minimum_rental_payments_due_after_five_years,
)

def compute_percentage_due_after_five_years() -> str:
    """Compute the percentage of future minimum rental payments due after five years."""
    total = get_total_future_minimum_rental_payments()
    later_years = get_future_minimum_rental_payments_due_after_five_years()

    if total == 0:
        raise ValueError("Total future minimum rental payments cannot be zero.")

    portion = later_years / total * 100  # convert to percentage
    # Round to one decimal place as the disclosure answers typically are formatted
    portion_rounded = round(portion, 1)
    return f"{portion_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute portion of rental payments due after 5 years.")
    parser.add_argument("--output", required=True, help="Path to the file where answer will be written")
    args = parser.parse_args()

    answer = compute_percentage_due_after_five_years()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()