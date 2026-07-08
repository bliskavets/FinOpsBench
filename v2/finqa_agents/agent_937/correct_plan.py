import argparse
from tools import (
    get_total_investing_activity_change,
    get_investing_activity_change_by_cause,
)


def compute_percentage(total: float, part: float) -> float:
    """Return percentage of *part* relative to *total*, rounded to one decimal."""
    if total == 0:
        raise ZeroDivisionError("Total amount is zero – cannot compute percentage.")
    return round((part / total) * 100, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the portion of the 2003 increase in net cash used in investing activities that is due to construction expenditures."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    year_of_interest = 2003

    # Step 1 – obtain the total change for 2003
    total_change = get_total_investing_activity_change(year_of_interest)

    # Step 2 – obtain the change attributed specifically to construction expenditures
    construction_change = get_investing_activity_change_by_cause(
        year_of_interest, "construction"
    )

    # Step 3 – compute the percentage contribution
    percentage = compute_percentage(total_change, construction_change)

    # Compose the final answer string in the expected format
    answer_str = f"{percentage}%"

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
