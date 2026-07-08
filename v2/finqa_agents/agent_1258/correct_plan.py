import argparse

# Import necessary tools from tools.py
from tools import calculate_year_over_year_change, determine_cfo_effect_from_receivables_change


def main():
    parser = argparse.ArgumentParser(description="Compute CFO impact from Receivables change using provided tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Use tool to obtain year-over-year change in Receivables
    # ------------------------------------------------------------------
    receivables_change = calculate_year_over_year_change(
        line_item="Receivables", base_year=2014, comparison_year=2015
    )

    # ------------------------------------------------------------------
    # Step-2: Translate that balance-sheet change into CFO impact.
    # A decrease in receivables (negative change) is an inflow → +CFO
    # ------------------------------------------------------------------
    cfo_effect = -receivables_change  # or use helper determine_cfo_effect_from_receivables_change
    # Alternatively, you could simply call:
    # cfo_effect = determine_cfo_effect_from_receivables_change(2014, 2015)

    # ------------------------------------------------------------------
    # Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(cfo_effect))


if __name__ == "__main__":
    main()
