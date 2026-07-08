import argparse
from typing import List

from tools import list_lifo_years_for_company, get_lifo_provision


def compute_total_successor_lifo(start_year: int, end_year: int) -> int:
    """Sum the successor LIFO provisions (in millions) between the two years
    inclusive and return the result rounded to the nearest whole million as an
    int.  The database is accessed only through the helper tools provided.
    """
    # 1. Discover all years that have successor‐level provisions recorded.
    years: List[int] = list_lifo_years_for_company("successor")

    # 2. Keep only the years within the requested window.
    target_years = [y for y in years if start_year <= y <= end_year]
    if not target_years:
        raise ValueError("No successor LIFO provision data found in the specified range.")

    # 3. Retrieve each provision amount and accumulate.
    total = 0.0
    for yr in target_years:
        amount = get_lifo_provision("successor", yr)
        total += amount

    # 4. Return as a whole number of millions (as in the reference answer).
    return int(round(total))


def main():
    parser = argparse.ArgumentParser(description="Compute total successor LIFO provisions (2007–2008).")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_total_successor_lifo(2007, 2008)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()