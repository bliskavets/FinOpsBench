import argparse
from tools import (
    get_total_obligation_amount,
    get_expected_pension_contribution,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description="Derives the percentage of pension/post-retirement plan contributions that are included in the total 'other long-term liabilities' category."
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written.")
    args = parser.parse_args()

    # --- Hop 1: obtain the overall bucket size (in millions) -----------------
    total_other_liabilities_mil = get_total_obligation_amount("other long-term liabilities")

    # --- Hop 2: obtain the specific piece that relates to pension plans -----
    pension_component_mil = get_expected_pension_contribution(2014)

    # --- Hop 3: perform the percentage calculation --------------------------
    answer = calculate_percentage(pension_component_mil, total_other_liabilities_mil, precision=1)

    # Persist the result so the evaluation script can pick it up
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
