import argparse
from tools_augmented import (
    list_child_segments,
    get_operating_income_by_segment,
    get_total_operating_income,
    calculate_percentage,
)


def compute_asia_pacific_income(year: int) -> float:
    """Aggregate the operating income of all Asia-Pacific child business units."""
    child_segments = list_child_segments("asia-pacific")
    if not child_segments:
        raise ValueError("No child segments found for Asia-Pacific – database inconsistent.")

    total = 0.0
    for seg in child_segments:
        income = get_operating_income_by_segment(seg, year, currency="USD")
        total += income
    return total


def main():
    parser = argparse.ArgumentParser(description="Derive the percentage share of Asia-Pacific operating income in 2016 using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Aggregate Asia-Pacific operating income from its child business units.
    apac_income_2016 = compute_asia_pacific_income(2016)

    # Step 2: Fetch total company operating income for 2016.
    total_income_2016 = get_total_operating_income(2016, currency="USD")

    # Step 3: Determine the percentage share.
    answer = calculate_percentage(apac_income_2016, total_income_2016, as_string=True)

    # Persist answer for evaluation.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()