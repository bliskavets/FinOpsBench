import argparse
import math
from pathlib import Path

from tools import (
    get_nonoperating_income_gaap,
    get_nonoperating_income_less_nci_adjusted,
)


def percentage_round_up(numerator: float, denominator: float, decimals: int = 2) -> str:
    """Return a percentage string rounded *up* to the required decimals.

    For example, 7 / 116 => 6.0344… %, rounded up to two decimals => 6.04%
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating percentage.")

    raw_pct = numerator / denominator * 100
    factor = 10 ** decimals
    pct_ceiled = math.ceil(raw_pct * factor) / factor  # always round *up*
    return f"{pct_ceiled:.{decimals}f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the requested BlackRock percentage for 2013.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # Step 1: Retrieve GAAP non-operating income (denominator)
    gaap_value_2013 = get_nonoperating_income_gaap(2013)

    # Step 2: Retrieve adjusted non-operating income less NCI (numerator)
    adjusted_value_2013 = get_nonoperating_income_less_nci_adjusted(2013)

    # Step 3: Calculate the percentage, rounded up to two decimals
    answer = percentage_round_up(adjusted_value_2013, gaap_value_2013, decimals=2)

    # Step 4: Persist the result
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
