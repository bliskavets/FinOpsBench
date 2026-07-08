import argparse

from tools import (
    get_effect_value,
    compute_percentage_change,
)

EFFECT_KEY = "effects_foreign_ops_tax_credits"


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage increase of the foreign operations tax effect between 2004 and 2006 using the provided tools.")
    parser.add_argument("--output", required=True, help="Destination file for the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Fetch raw numbers from the database via the abstraction tool
    # ------------------------------------------------------------------
    value_2006 = get_effect_value(EFFECT_KEY, 2006)
    value_2004 = get_effect_value(EFFECT_KEY, 2004)

    # ------------------------------------------------------------------
    # Step 2: Compute the percentage change utilising the helper tool
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(value_2006, value_2004)

    # ------------------------------------------------------------------
    # Step 3: Format the result as an integer percentage string
    # ------------------------------------------------------------------
    if pct_change.is_integer():
        answer_str = f"{int(pct_change)}%"
    else:
        answer_str = f"{pct_change:.2f}%"

    # ------------------------------------------------------------------
    # Step 4: Persist answer to the requested output path
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()