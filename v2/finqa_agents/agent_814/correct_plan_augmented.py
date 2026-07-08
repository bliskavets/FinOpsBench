import argparse
from tools_augmented import (
    get_year_id,
    get_component_amount,
    calculate_percentage_change,
)

# ------------------------------------------------------------
# correct_plan_augmented.py
# ------------------------------------------------------------
# This script contains the *authoritative* step-by-step solution that
# an ideal agent should be able to discover with the provided tools.
# It fetches the “balance_end_of_year” component for 2017 and 2016 and
# computes the percentage change between them.
# ------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the % change in gross liability for unrecognized tax benefits (2016 → 2017) using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # --- Hop 1: translate fiscal years into internal surrogate keys ---
    year_id_2017 = get_year_id(2017)
    year_id_2016 = get_year_id(2016)

    # --- Hop 2: fetch the balance_end_of_year component for each year ---
    balance_2017 = get_component_amount(year_id_2017, "balance_end_of_year")
    balance_2016 = get_component_amount(year_id_2016, "balance_end_of_year")

    # --- Hop 3: calculate the percentage change (helper tool) ---
    pct_change = calculate_percentage_change(balance_2017, balance_2016, round_to=1)

    # --- Hop 4: format with sign indicator and single decimal place ---
    answer_str = f"{pct_change:+.1f}%" if pct_change > 0 else f"{pct_change:.1f}%"

    # Write out the answer so the evaluation harness can pick it up
    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
