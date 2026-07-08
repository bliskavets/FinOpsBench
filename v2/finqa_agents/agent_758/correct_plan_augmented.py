import argparse

from tools_augmented import (
    resolve_year_descriptor,
    get_commitments_for_year,
    sum_amounts,
    calculate_total_minimum_commitments,
    calculate_percentage,
)


def solve_question() -> str:
    """Compute the percentage for 2012 minimum commitments vs. total.

    Steps (using the augmented tool-set):
        1. Translate the textual descriptor "2012" ➜ internal `year_id`.
        2. Fetch *minimum* commitments for that year and aggregate them.
        3. Compute the grand-total of *all* minimum commitments (all years).
        4. Calculate and format the percentage with one decimal place.
    """
    # Step 1 – descriptor ➜ surrogate key
    year_id_2012 = resolve_year_descriptor("2012")

    # Step 2 – retrieve numerical amounts (list[int]) for that year & type
    min_commitments_2012 = get_commitments_for_year(year_id_2012, commitment_type="minimum")
    amount_2012 = sum_amounts(min_commitments_2012)

    # Step 3 – aggregate across *all* years (denominator)
    total_minimum_commitments = calculate_total_minimum_commitments()

    # Step 4 – compute percentage (formatted string, one decimal place)
    return calculate_percentage(amount_2012, total_minimum_commitments, decimal_places=1)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) that solves the sponsorship percentage question using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = solve_question()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()