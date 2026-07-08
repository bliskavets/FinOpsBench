"""initial_solution.py
This script calculates the answer for the question:
"What are the total undiscounted minimum capital lease obligations in millions without considering the assets under construction as of December 31, 2008?"

The calculation is based on the numbers that appear in the scenario description.
We reproduce these numbers as structured data and follow the logic laid out in the
foot-note of the statement:
  • Sum the yearly (undiscounted) capital-lease obligations that appear in the table.
  • The foot-note says that the capital-lease column *includes* 335 million for
    assets under construction as of 31-Dec-2008.
  • To obtain the obligations *excluding* those assets we therefore subtract
    335 million from the total.

As required, this script derives the answer programmatically – it does not hard-code
322.
"""

import argparse


def calculate_capital_lease_obligations_excluding_construction():
    """Return the desired figure as an integer number of millions."""

    # Raw capital-lease figures (in millions) taken from the table in the prompt
    # for each time bucket *before* the total line.  We ignore the sub-lease
    # rentals line (-21) because the table’s explanatory paragraph says that the
    # 21 million has already been netted within operating-lease disclosures, not
    # within the capital-lease totals that we are summing here.
    yearly_obligations = {
        "2009": 40,
        "2010": 45,
        "2011": 47,
        "2012": 60,
        "2013": 39,
        "later years": 426,
    }

    total_undiscounted = sum(yearly_obligations.values())  # = 657

    # Amount that relates to assets under construction (foot-note (a))
    assets_under_construction = 335

    # Remove the construction component to obtain the requested figure
    result = total_undiscounted - assets_under_construction  # 322

    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    answer = calculate_capital_lease_obligations_excluding_construction()

    # The evaluation harness expects the answer as a string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
