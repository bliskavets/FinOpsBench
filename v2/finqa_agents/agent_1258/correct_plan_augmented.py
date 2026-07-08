import argparse

# Import augmented tool functions
from tools_augmented import (
    calculate_year_over_year_change,
    interpret_working_capital_change,
)

"""
correct_plan_augmented.py
=========================
This script shows **one valid reasoning chain** an agent could follow using the
augmented tool-set to obtain the answer to the question:

    "how is cash flow from operating activities affected by the change in
     receivables from 2014 to 2015?"

Logical steps implemented here (and mirroring what an agent should do):

1. Use `calculate_year_over_year_change` to work out how the *Receivables* line
   changed between 2014 and 2015.
2. Feed that balance-sheet delta into `interpret_working_capital_change` – that
   tool encapsulates the accounting rule that a *decrease* in Receivables is a
   *positive* cash-flow adjustment (and vice-versa).
3. Persist the resulting CFO impact (+7,341) to the output file provided via
   `--output`.

Note:  The numbers in the augmented database have been engineered so that they
reconcile exactly with the original scenario (39,976 vs 47,317).  Therefore the
final answer remains 7,341.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Derive CFO impact from Receivables change using augmented tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer should be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Obtain the year-over-year change in Receivables
    # ------------------------------------------------------------------
    receivables_change = calculate_year_over_year_change(
        line_item="Receivables", base_year=2014, comparison_year=2015
    )

    # ------------------------------------------------------------------
    # Step 2: Translate that change into CFO impact according to working-
    #         capital mechanics (decrease → inflow, increase → outflow)
    # ------------------------------------------------------------------
    cfo_effect = interpret_working_capital_change("Receivables", receivables_change)

    # ------------------------------------------------------------------
    # Step 3: Persist the result – must be plain text number for grading
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(cfo_effect))


if __name__ == "__main__":
    main()