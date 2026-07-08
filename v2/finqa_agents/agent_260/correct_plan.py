import argparse
from pathlib import Path

# Import the public tools crafted in step-3
from tools import (
    get_all_descriptions_containing,
    filter_descriptions_by_year,
    sum_amounts_for_descriptions,
    get_net_proceeds,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Identify every floating-rate note in the database
    # ------------------------------------------------------------------
    floating_descs = get_all_descriptions_containing("floating rate")

    # ------------------------------------------------------------------
    # Step-2: Keep only those tied to the 2015 and 2016 maturities
    # ------------------------------------------------------------------
    target_years = [2015, 2016]
    floating_15_16_descs = filter_descriptions_by_year(floating_descs, target_years)

    if not floating_15_16_descs:
        raise RuntimeError("Did not find any floating-rate descriptions for 2015 or 2016 – database may be wrong.")

    # ------------------------------------------------------------------
    # Step-3: Sum the notional amounts (in millions) for the selected notes
    # ------------------------------------------------------------------
    floating_total = sum_amounts_for_descriptions(floating_15_16_descs)

    # ------------------------------------------------------------------
    # Step-4: Fetch the net proceeds value
    # ------------------------------------------------------------------
    net_proceeds = get_net_proceeds()

    # ------------------------------------------------------------------
    # Step-5: Compute the percentage (rounded to two decimals)
    # ------------------------------------------------------------------
    answer = calculate_percentage(floating_total, net_proceeds, precision=2)

    # ------------------------------------------------------------------
    # Output the answer so the evaluation harness can pick it up.
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()
