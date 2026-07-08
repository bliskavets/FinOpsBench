import argparse
from tools_augmented import (
    list_instruments_for_year,
    get_maturity_for_instrument_and_year,
    sum_amounts,
    calculate_relative_percentage,
)


def compute_year_total(calendar_year: int) -> int:
    """Compute the total scheduled debt maturity for *calendar_year*.

    We deliberately do NOT call the single aggregated helper
    `get_total_maturity_for_year` so that the exemplar solution exercises
    multiple tools (→ longer reasoning chain).  Concretely, we:

    1. Fetch the list of instrument names that have a maturity in the target
       year.
    2. Retrieve every individual instrument-level maturity for that year.
    3. Sum the granular amounts with the generic math utility.
    """
    instrument_names = list_instruments_for_year(calendar_year)

    per_instrument_amounts = [
        get_maturity_for_instrument_and_year(name, calendar_year)
        for name in instrument_names
    ]

    total_amount = sum_amounts(per_instrument_amounts)
    return total_amount


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Step A – Derive year-specific totals through a multi-hop path.
    # --------------------------------------------------------------
    total_2010 = compute_year_total(2010)
    total_2006 = compute_year_total(2006)

    # --------------------------------------------------------------
    # Step B – Convert the ratio into a human-readable percentage.
    # --------------------------------------------------------------
    answer = calculate_relative_percentage(total_2010, total_2006)

    # --------------------------------------------------------------
    # Step C – Persist the answer so the evaluation harness can read it.
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()