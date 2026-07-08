import argparse
from tools import get_doors_for_region_on_date, get_total_doors_on_date

def compute_percentage(part: int, whole: int) -> str:
    """Helper that returns the percentage (rounded to nearest whole) formatted as a string with a % sign."""
    if whole == 0:
        raise ValueError("Total doors cannot be zero when calculating percentage.")
    pct = round((part / whole) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # All figures requested are for fiscal year-end March 29, 2014
    as_of_date = "2014-03-29"

    # Step 1: obtain the number of doors in Asia on that date (tool #1)
    asia_doors = get_doors_for_region_on_date("Asia", as_of_date)

    # Step 2: obtain the company-wide total number of doors on that date (tool #2)
    total_doors = get_total_doors_on_date(as_of_date)

    # Step 3: compute the percentage representation
    answer = compute_percentage(asia_doors, total_doors)

    # Persist the answer so that the evaluation script can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
