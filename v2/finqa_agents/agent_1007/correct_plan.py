import argparse
import math

from tools import (
    get_financing_balance_millions,
    convert_millions_to_billions,
    get_fair_value_component_billions,
)


CATEGORY = "securities purchased under resale agreements"
YEAR = 2010


def compute_answer() -> str:
    """Follow the multi-hop path that an agent is expected to take.

    Steps
    -----
    1. Retrieve the 2010 balance (in *millions*).
    2. Convert that figure to *billions*.
    3. Apply the rounding convention used in JPMorgan Chase’s financial
       statements: round *up* to the next 0.1 billion (ceil to 1-decimal).
       This produces the headline number that appears in the report.
    4. Retrieve the 2010 fair-value component (already in billions).
    5. Subtract the fair-value component from the headline balance.
    6. Round the final result to one decimal place and return it as a string.
    """

    # Step 1.
    balance_millions = get_financing_balance_millions(YEAR, CATEGORY)

    # Step 2.
    balance_billions_raw = convert_millions_to_billions(balance_millions)

    # Step 3.  Round *up* to the next 0.1 billion (ceil on the first decimal).
    balance_billions_display = math.ceil(balance_billions_raw * 10) / 10.0

    # Step 4.
    fv_component_billions = get_fair_value_component_billions(YEAR, CATEGORY)

    # Step 5.
    adjusted_billions = balance_billions_display - fv_component_billions

    # Step 6.
    return str(round(adjusted_billions, 1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
