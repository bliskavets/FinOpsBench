#!/usr/bin/env python3
"""
Initial solution script for answering the question:

For pension expense, does a .5% ( .5 % ) decrease in discount rate have a greater impact than a .5% ( .5 % ) decrease in expected long-term return on assets?

The script relies only on the scenario description (including the table that
appears inside the description).  It extracts the two dollar amounts from the
text, compares them and writes "yes" or "no" to the file supplied via the
--output argument.
"""

import argparse
import re
import sys
from pathlib import Path

SCENARIO = """
the discount rate used to measure pension obligations is determined by comparing the expected future benefits that will be paid under the plan with yields available on high quality corporate bonds of similar duration .
...
----
Table:

|change in assumption ( a )|estimatedincrease/ ( decrease ) to 2015pensionexpense ( in millions )|
|-|-|
|.5% ( .5 % ) decrease in discount rate|$ 18|
|.5% ( .5 % ) decrease in expected long-term return on assets|$ 22|
|.5% ( .5 % ) increase in compensation rate|$ 2|
----

( a ) the impact is the effect of changing the specified assumption while holding all other assumptions constant .
our pension plan contribution requirements are not particularly sensitive to actuarial assumptions .
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_impact_amounts(text: str):
    """Return the dollar impacts for the two assumptions of interest.

    The function searches for lines in the table that mention
        1. ".5% decrease in discount rate"
        2. ".5% decrease in expected long-term return on assets"

    and extracts the accompanying dollar figures, returning them as integers
    (positive numbers, already representing the absolute magnitude in
    millions of USD).
    """
    # We work line by line to stay robust.
    discount_rate_amount = None
    expected_return_amount = None

    # Pre-compile a regex that captures something like "$ 18" or "$18" and
    # returns the numeric part.
    amount_re = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)")

    for line in text.splitlines():
        line_lower = line.lower()
        if "decrease in discount rate" in line_lower:
            m = amount_re.search(line)
            if m:
                discount_rate_amount = float(m.group(1))
        elif "decrease in expected long-term return on assets" in line_lower:
            m = amount_re.search(line)
            if m:
                expected_return_amount = float(m.group(1))

    if discount_rate_amount is None or expected_return_amount is None:
        raise ValueError("Could not locate both required amounts in the scenario text.")

    return discount_rate_amount, expected_return_amount


def answer_question(discount_amt: float, expected_return_amt: float) -> str:
    """Return 'yes' if the discount-rate impact is greater, else 'no'."""
    return "yes" if discount_amt > expected_return_amt else "no"

# ---------------------------------------------------------------------------
# Main execution
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    disc_amt, exp_ret_amt = extract_impact_amounts(SCENARIO)
    result = answer_question(disc_amt, exp_ret_amt)

    # Write the result to the specified output file
    Path(args.output).write_text(result)


if __name__ == "__main__":
    main()
