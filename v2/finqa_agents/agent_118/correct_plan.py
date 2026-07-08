#!/usr/bin/env python3
"""
correct_plan.py

Deterministic "oracle" implementation of the reasoning chain that an agent is
supposed to discover by using the available tools defined in tools.py.

The question we must solve is:
    "what is the fluctuation of the credit spread in 2008 and 2009 , in basis points?"

Using the tool layer we must:
    1. Fetch the DVA sensitivity (in millions of USD per 1-bp move) for 2008.
    2. Fetch the same metric for 2009.
    3. Compute the percentage change from 2008 to 2009.  Per the wording of the
       original annual-report excerpt, this percentage value is interpreted as
       the fluctuation in basis points that the question asks for.

The script writes the numeric answer (as a string, e.g. "5.4") to the file path
supplied via --output.  If --output is omitted, the result is printed to stdout.
"""

import argparse
from pathlib import Path

from tools import fetch_dva_sensitivity, calculate_percentage_change


def derive_credit_spread_fluctuation():
    """Carry out the 3-step computation and return the answer as a string."""
    sensitivity_2008 = fetch_dva_sensitivity(2008)
    sensitivity_2009 = fetch_dva_sensitivity(2009)

    fluctuation = calculate_percentage_change(sensitivity_2008, sensitivity_2009)

    # Convert to string with one decimal place, matching rounding inside the tool.
    return f"{fluctuation:.1f}"


def main():
    parser = argparse.ArgumentParser(description="Compute credit-spread fluctuation (basis points).")
    parser.add_argument("--output", type=Path, default=None, help="Where to write the answer (stdout if omitted)")
    args = parser.parse_args()

    answer = derive_credit_spread_fluctuation()

    if args.output is None:
        print(answer)
    else:
        args.output.write_text(answer)


if __name__ == "__main__":
    main()
