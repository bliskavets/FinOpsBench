#!/usr/bin/env python
"""
initial_solution.py
-------------------
This script calculates the percentage of class b-3 common stock relative to the total
class b common stocks in 2009 using the figures provided in the scenario table.
It can be run as a standalone script:

python initial_solution.py --output answer.txt

The result (a string such as "41.9%") will be written to the file supplied via
--output.
"""

import argparse
from decimal import Decimal, ROUND_HALF_UP


def get_class_b_shares_2009():
    """Return a dictionary with the share counts (in thousands) for each class B
    common stock for the year 2009 as extracted from the scenario table.

    The values are taken directly from the scenario description (all numbers are
    expressed in thousands):
        class b-1 common stock : 0.6
        class b-2 common stock : 0.8
        class b-3 common stock : 1.3
        class b-4 common stock : 0.4
    """
    return {
        "class b-1 common stock": Decimal("0.6"),
        "class b-2 common stock": Decimal("0.8"),
        "class b-3 common stock": Decimal("1.3"),
        "class b-4 common stock": Decimal("0.4"),
    }


def compute_percentage(class_b_shares_2009):
    """Compute the percentage of class b-3 stock relative to the total class B
    common stock for 2009.

    Args:
        class_b_shares_2009 (dict[str, Decimal]): mapping of stock class → share
            count in thousands.
    Returns:
        str: percentage rounded to one decimal place, formatted with a trailing
            percent sign (e.g. "41.9%").
    """
    total = sum(class_b_shares_2009.values())
    numerator = class_b_shares_2009["class b-3 common stock"]

    # Calculate percentage
    percentage = (numerator / total) * Decimal(100)

    # Round to one decimal place using HALF_UP (standard rounding)
    rounded = percentage.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

    return f"{rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    class_b_shares_2009 = get_class_b_shares_2009()
    answer = compute_percentage(class_b_shares_2009)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()