import argparse

from tools_augmented import (
    find_year_id,
    find_scenario_type_id,
    fetch_impact_musd,
    compute_ratio,
)

def main(output_path: str):
    """Compute the 2018 ratio of the 10% interest-rate increase impact to the
    10% decrease impact using only the high-level tools exposed in
    tools_augmented.py.

    Logical steps:
    1. Translate calendar year 2018 → internal surrogate key (year_id).
    2. Look up the scenario_type identifiers for a 10 % *increase* and a
       10 % *decrease* in interest rates.
    3. Pull the recorded impacts (in millions USD) for each scenario.
    4. Derive the ratio (increase ÷ decrease) rounded to one decimal place.
    5. Persist the final answer to the requested output file.
    """

    # Step 1 – map the human year to the DB surrogate key
    year_id_2018 = find_year_id(2018)

    # Step 2 – scenario type identifiers for the two shocks we care about
    increase_scenario_id = find_scenario_type_id("interest_rate", 10, "increase")
    decrease_scenario_id = find_scenario_type_id("interest_rate", 10, "decrease")

    # Step 3 – fetch the actual numeric impacts
    inc_impact_musd = fetch_impact_musd(year_id_2018, increase_scenario_id)
    dec_impact_musd = fetch_impact_musd(year_id_2018, decrease_scenario_id)

    # Step 4 – calculate the ratio and round to a single decimal place
    ratio = compute_ratio(inc_impact_musd, dec_impact_musd, precision=1)

    # Step 5 – write out the answer exactly as expected (e.g., "-1.1")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"{ratio:.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Derive 2018 interest-rate shock ratio via augmented tools.")
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()

    main(args.output)
