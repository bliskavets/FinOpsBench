import argparse
from tools import (
    get_total_contractual_obligations,
    get_amount_due_in_period,
)

def calculate_percentage(part: float, whole: float) -> str:
    """Return percentage (one decimal) formatted with a % sign."""
    if whole == 0 or part is None or whole is None:
        return "0%"
    percent = (part / whole) * 100
    return f"{percent:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute percent of long-term debt due in <1 year for 2011"
    )
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    fiscal_year = 2011
    category = "long-term debt"

    total = get_total_contractual_obligations(fiscal_year, category)
    due_lt1 = get_amount_due_in_period(fiscal_year, category, "less_than_1_year")

    answer = calculate_percentage(due_lt1, total)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
