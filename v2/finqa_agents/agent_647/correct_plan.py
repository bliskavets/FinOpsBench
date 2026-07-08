import argparse
from tools import (
    get_obligation_amount,
    get_total_contractual_obligations,
)

def compute_percentage(part: float, total: float) -> int:
    """Return *rounded* percentage of `part` over `total`."""
    if total == 0:
        raise ZeroDivisionError("Total is zero – cannot compute percentage.")
    return round((part / total) * 100)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of 2015 purchase obligations over total contractual obligations."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    year = 2015

    # 1. Fetch the two key numeric values through the provided tools.
    purchase_2015 = get_obligation_amount("purchase_obligations", year)
    total_2015 = get_total_contractual_obligations(year)

    if purchase_2015 is None or total_2015 is None:
        raise ValueError("Missing data in the synthetic database – cannot proceed.")

    # 2. Compute the percentage (rounded to the nearest whole number).
    percentage = compute_percentage(purchase_2015, total_2015)

    # 3. Prepare the final answer as a string with the percent sign.
    answer = f"{percentage}%"

    # 4. Persist the answer to the requested output file.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
