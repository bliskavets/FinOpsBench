import argparse
import os
from statistics import mean

# Import augmented tool-set abstractions
from tools_augmented import (
    list_award_ids_for_year,
    get_grant_date_fair_values,
    compute_arithmetic_mean,
    calculate_percentage_change,
)

def compute_yearly_average(year: int) -> float:
    """Helper that derives the *average* grant-date fair value for *year*.

    The calculation is performed in two hops via the augmented tools:
    1. Retrieve all *award_id*s for the year.
    2. For each award, fetch its fair-value list (currently length==1 but the
       interface is future-proof) and collect the values.
    3. Compute the arithmetic mean of all collected values.
    """
    award_ids = list_award_ids_for_year(year)
    if not award_ids:
        raise ValueError(f"No share-awards found for year {year}.")

    all_values = []
    for aid in award_ids:
        all_values.extend(get_grant_date_fair_values(aid))

    # Use the tool for mean calculation to keep the agent-level API consistent
    return compute_arithmetic_mean(all_values)


def main():
    parser = argparse.ArgumentParser(description="Correct plan (augmented) to compute percentage change.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Derive average grant-date fair values for 2006 and 2007 separately
    # ---------------------------------------------------------------------
    avg_2006 = compute_yearly_average(2006)
    avg_2007 = compute_yearly_average(2007)

    # ------------------------------------------------------------
    # 2. Compute the percentage change from 2006 → 2007
    # ------------------------------------------------------------
    pct_change = calculate_percentage_change(avg_2006, avg_2007)

    # ------------------------------------------------------------
    # 3. Format answer string (one decimal place as in expected output)
    # ------------------------------------------------------------
    answer = f"{pct_change:.1f}%"

    # Write result to the designated output path
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
