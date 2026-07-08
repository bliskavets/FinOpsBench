import argparse

from tools import (
    get_quarter_high_price,
    get_quarter_dividend,
    is_first_value_higher,
)


def derive_answer() -> str:
    """Derive the yes/no answer strictly by composing the public tools.

    The logic mirrors the verbal requirement: BOTH the *high share price* and
    the *dividend per share* for Q1-2011 must exceed the respective Q4-2011
    figures for the answer to be "yes".
    """

    # ------------------------------------------------------------------
    # 1. Fetch the scalar figures via the database-access tools.
    # ------------------------------------------------------------------
    q1_high = get_quarter_high_price(2011, "1st")
    q4_high = get_quarter_high_price(2011, "4th")

    q1_div = get_quarter_dividend(2011, "1st")
    q4_div = get_quarter_dividend(2011, "4th")

    # ------------------------------------------------------------------
    # 2. Compare values through the dedicated comparison helper.
    # ------------------------------------------------------------------
    is_price_higher = is_first_value_higher(q1_high, q4_high)
    is_div_higher = is_first_value_higher(q1_div, q4_div)

    # ------------------------------------------------------------------
    # 3. Combine the Booleans into the final yes/no verdict.
    # ------------------------------------------------------------------
    return "yes" if (is_price_higher and is_div_higher) else "no"


def main():
    parser = argparse.ArgumentParser(description="Execute the canonical plan to answer the Vornado quarterly question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer string will be written.")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
