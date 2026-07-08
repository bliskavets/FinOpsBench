#!/usr/bin/env python
"""
initial_solution.py

This script contains a *hard-coded* copy of the scenario description that was given
in the task statement and **parses** it in order to compute the percentage change
in rent expenses included in Selling, General and Administrative (SG&A) expense
from 2014 to 2015.

The important requirement is that the script does **not** simply print the known
answer.  Instead it demonstrates the reasoning process by extracting the needed
numbers directly from the scenario text, performing the mathematical
computation and writing the resulting answer to the file supplied through the
`--output` argument.

The expected answer, after rounding to the nearest whole percent, is `41%`.
"""

import argparse
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Scenario description (identical to the one provided in the prompt)
# ---------------------------------------------------------------------------
SCENARIO_DESCRIPTION = (
    "interest expense , net was $ 26.4 million , $ 14.6 million , and $ 5.3 million "
    "for the years ended december 31 , 2016 , 2015 and 2014 , respectively . "
    "interest expense includes the amortization of deferred financing costs , bank fees , "
    "capital and built-to-suit lease interest and interest expense under the credit and "
    "other long term debt facilities . amortization of deferred financing costs was $ 1.2 "
    "million , $ 0.8 million , and $ 0.6 million for the years ended december 31 , 2016 , "
    "2015 and 2014 , respectively . the company monitors the financial health and stability "
    "of its lenders under the credit and other long term debt facilities , however during any "
    "period of significant instability in the credit markets lenders could be negatively "
    "impacted in their ability to perform under these facilities . 6 . commitments and "
    "contingencies obligations under operating leases the company leases warehouse space , "
    "office facilities , space for its brand and factory house stores and certain equipment "
    "under non-cancelable operating leases . the leases expire at various dates through 2033 , "
    "excluding extensions at the company 2019s option , and include provisions for rental "
    "adjustments . the table below includes executed lease agreements for brand and factory "
    "house stores that the company did not yet occupy as of december 31 , 2016 and does not "
    "include contingent rent the company may incur at its stores based on future sales above "
    "a specified minimum or payments made for maintenance , insurance and real estate taxes . "
    "the following is a schedule of future minimum lease payments for non-cancelable real "
    "property operating leases as of december 31 , 2016 as well as significant operating "
    "lease agreements entered into during the period after december 31 , 2016 through the "
    "date of this report : ( in thousands ) . included in selling , general and administrative "
    "expense was rent expense of $ 109.0 million , $ 83.0 million and $ 59.0 million for the "
    "years ended december 31 , 2016 , 2015 and 2014 , respectively , under non-cancelable "
    "operating lease agreements . included in these amounts was contingent rent expense of "
    "$ 13.0 million , $ 11.0 million and $ 11.0 million for the years ended december 31 , "
    "2016 , 2015 and 2014 , respectively . sports marketing and other commitments within "
    "the normal course of business , the company enters into contractual commitments in "
    "order to promote the company 2019s brand and products . these commitments include "
    "sponsorship agreements with teams and athletes on the collegiate and professional "
    "levels , official supplier agreements , athletic event sponsorships and other marketing "
    "commitments . the following is a schedule of the company 2019s future minimum payments "
    "under its sponsorship and other marketing agreements as of december 31 ."
)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_rent_expenses(text: str):
    """Extract the rent expenses for 2016, 2015 and 2014 from the scenario text.

    The sentence of interest looks like:
        "included in selling , general and administrative expense was rent expense of
         $ 109.0 million , $ 83.0 million and $ 59.0 million for the years ended
         december 31 , 2016 , 2015 and 2014 , respectively ..."

    We use a regular expression with a back-reference to capture the three
    consecutive amounts that precede the phrase "for the years ended".
    """
    # Regex explanation:
    #  - we lazily match any characters until we see the phrase
    #      "rent expense of"
    #  - then we capture three monetary amounts of the form $ <number>[.number]
    #    separated by commas.
    #  - we make the expression rather permissive with optional whitespace.
    rent_pattern = re.compile(
        r"rent\s+expense\s+of\s+\$\s*([0-9]+(?:\.[0-9]+)?)\s*million\s*,\s*\$\s*"
        r"([0-9]+(?:\.[0-9]+)?)\s*million\s*and\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*"
        r"million\s*for\s+the\s+years\s+ended",
        flags=re.IGNORECASE,
    )

    match = rent_pattern.search(text)
    if not match:
        raise ValueError("Could not locate rent expense amounts in the text.")

    # The order in the sentence is: 2016, 2015, 2014
    rent_2016, rent_2015, rent_2014 = map(float, match.groups())
    return {
        2014: rent_2014,
        2015: rent_2015,
        2016: rent_2016,
    }


def compute_percentage_change(old: float, new: float, precision: int = 0) -> str:
    """Return the percentage change from *old* to *new* as a percentage string.

    The result is rounded to *precision* decimal places (default 0) and has a
    trailing percent sign, e.g. "41%".
    """
    if old == 0:
        raise ZeroDivisionError("Original value is zero, cannot compute percentage change.")
    change = (new - old) / old * 100
    # Round and format with no decimal places (as in the expected answer)
    return f"{round(change, precision):.0f}%"


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in rent expense from 2014 to 2015.")
    parser.add_argument("--output", required=True, help="Path to write the output answer.")
    args = parser.parse_args()

    # Extract numbers
    rent_expenses = extract_rent_expenses(SCENARIO_DESCRIPTION)
    rent_2014 = rent_expenses[2014]
    rent_2015 = rent_expenses[2015]

    # Compute percentage change
    answer = compute_percentage_change(rent_2014, rent_2015)

    # Write answer
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
