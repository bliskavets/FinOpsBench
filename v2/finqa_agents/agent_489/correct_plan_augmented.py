import argparse

from tools_augmented import (
    get_year_id,
    get_reserve_type_id,
    get_reserve_amount_components,
    sum_amounts,
)


def compute_unfunded_commitment_for_year(year: int) -> int:
    """Return the total unfunded-commitment reserve (in millions) for *year*.

    The function performs the following logical hops:
      1. Convert the human year (e.g. 2008) into the internal surrogate *year_id*.
      2. Convert the textual reserve type ("unfunded_commitments") into its
         internal *reserve_type_id*.
      3. Retrieve the individual amount components for the given (year_id,
         reserve_type_id) combination.
      4. Aggregate the individual component amounts via an explicit SUM call.
    """
    year_id = get_year_id(year)
    reserve_type_id = get_reserve_type_id("unfunded_commitments")

    components = get_reserve_amount_components(year_id, reserve_type_id)
    # components is a list of (component, amount_millions) tuples.
    amounts = [amt for _component, amt in components]

    return sum_amounts(amounts)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the total unfunded-commitment reserve for 2008 and 2007 using augmented tools.",
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Target fiscal years, as required by the question.
    target_years = [2008, 2007]

    # Compute per-year reserves, then aggregate.
    total_reserve = 0
    for yr in target_years:
        yearly_reserve = compute_unfunded_commitment_for_year(yr)
        total_reserve += yearly_reserve

    # Persist the final answer (as a plain integer string) for downstream tests.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(total_reserve))


if __name__ == "__main__":
    main()