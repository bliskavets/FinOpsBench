import argparse
from tools import (
    get_option_fair_value,
    compute_difference,
    compute_percentage_change,
)


def main():
    """Use high-level tools to compute the required percentage change answer."""
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in option fair value from 2015 to 2016."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Retrieve the weighted-average fair values through DB tools
    # ------------------------------------------------------------------
    fair_value_2016 = get_option_fair_value(2016)
    fair_value_2015 = get_option_fair_value(2015)

    # ------------------------------------------------------------------
    # Step-2: Compute raw difference then percentage change utilities
    # ------------------------------------------------------------------
    delta = compute_difference(fair_value_2016, fair_value_2015)
    pct_change = compute_percentage_change(delta, fair_value_2015)

    # ------------------------------------------------------------------
    # Step-3: Format the answer to one decimal place followed by "%"
    # ------------------------------------------------------------------
    answer = f"{pct_change:.1f}%"

    # Persist the result so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()