import argparse
from tools import (
    get_capital_ratio_value,
    compute_percent_change,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percent change in Entergy's debt-to-capital ratio from 2012 to 2013 by using the provided tools."
    )
    parser.add_argument("--output", required=True, help="File path to store the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Pull the ratio values for the two comparison years.
    # ------------------------------------------------------------------
    ratio_name = "debt_to_capital"
    value_2013 = get_capital_ratio_value(ratio_name, 2013)
    value_2012 = get_capital_ratio_value(ratio_name, 2012)

    if value_2013 is None or value_2012 is None:
        raise RuntimeError("Needed ratio values are missing from the database.")

    # ------------------------------------------------------------------
    # Step-2: Compute the absolute percent change.
    # ------------------------------------------------------------------
    pct_change = compute_percent_change(value_2013, value_2012, absolute=True)

    # ------------------------------------------------------------------
    # Step-3: Nicely format the result to two decimals with a percent sign.
    # ------------------------------------------------------------------
    answer = format_percentage(pct_change, precision=2)

    # ------------------------------------------------------------------
    # Step-4: Persist the answer so that the evaluation script can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also return the answer from main (useful for interactive calls).
    return answer


if __name__ == "__main__":
    main()
