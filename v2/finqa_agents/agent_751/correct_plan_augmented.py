import argparse
from tools_augmented import (
    list_years_with_reserve_data,
    get_components_for_year,
    is_component_included_in_gross,
    compute_sum,
    calculate_percentage_change,
)

# -----------------------------------------------------------------------------
# Reference solution that demonstrates one legitimate multi-hop reasoning path
# through the augmented toolset in order to answer:
#     "What is the percentage change in gross reserves from 2011 to 2012?"
# -----------------------------------------------------------------------------

TARGET_YEARS = (2011, 2012)


def compute_gross_for_year(year: int) -> float:
    """Aggregate all reserve components that are flagged as part of gross."""
    # 1) Pull every component for the given year.
    components = get_components_for_year(year)

    # 2) Retain only those that are marked as contributing to gross reserves.
    included_amounts = []
    for code, amount in components:
        if is_component_included_in_gross(code):
            included_amounts.append(amount)
    # 3) Sum them up.
    return compute_sum(included_amounts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Optional sanity check: ensure both target years exist in the DB
    available_years = list_years_with_reserve_data()
    for yr in TARGET_YEARS:
        if yr not in available_years:
            raise RuntimeError(f"Reserve data for year {yr} is missing from DB, cannot proceed.")

    # Step A: compute gross reserve totals for 2011 and 2012 via component roll-up
    gross_2011 = compute_gross_for_year(2011)  # expected 499.9
    gross_2012 = compute_gross_for_year(2012)  # expected 442.8

    # Step B: compute the percentage change (2011 ➜ 2012)
    pct_change = calculate_percentage_change(gross_2012, gross_2011)

    # Step C: format with one decimal place, matching the disclosure style
    answer = f"{pct_change:.1f}%"

    # Step D: persist so the evaluation harness can read it later
    with open(args.output, "w") as fout:
        fout.write(answer)


if __name__ == "__main__":
    main()
