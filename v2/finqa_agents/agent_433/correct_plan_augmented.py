import argparse
from tools_augmented import (
    list_available_award_categories,
    get_years_for_award_category,
    get_vested_units,
    compute_average,
)


def main():
    """Follow the multi-hop path through the augmented tool-set to compute
    the answer to:
        "What was the average approximate vested performance share units
         from 2011 to 2013?"

    Hop-1  – discover that a category called "performance" exists.
    Hop-2  – list fiscal years that have vested-unit entries for that category.
    Hop-3  – retrieve the vested-unit figure for each of years 2011-2013.
    Hop-4  – compute the arithmetic mean (1-decimal rounding).
    """
    parser = argparse.ArgumentParser(
        description="Compute the target answer using augmented tools",
    )
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Hop-1: find the award category of interest (performance).
    # ------------------------------------------------------------------
    categories = list_available_award_categories()
    if "performance" not in categories:
        raise RuntimeError("Expected 'performance' category not found in DB.")

    target_category = "performance"

    # ------------------------------------------------------------------
    # Hop-2: discover what fiscal years have vested-unit data for that category.
    # ------------------------------------------------------------------
    years_for_category = get_years_for_award_category(target_category)

    # We only need 2011-2013 inclusive per the question.
    target_years = [yr for yr in years_for_category if 2011 <= yr <= 2013]
    if len(target_years) != 3:
        raise RuntimeError("Did not locate all three target fiscal years (2011-2013).")

    # ------------------------------------------------------------------
    # Hop-3: fetch vested-unit values for each target year.
    # ------------------------------------------------------------------
    vested_values = [
        get_vested_units(target_category, yr) for yr in sorted(target_years)
    ]

    # ------------------------------------------------------------------
    # Hop-4: compute the average rounded to one decimal place.
    # ------------------------------------------------------------------
    answer = compute_average(vested_values)

    # ------------------------------------------------------------------
    # Persist the answer so that the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
