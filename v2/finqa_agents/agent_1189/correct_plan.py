import argparse

from tools import (
    get_expected_return_on_plan_assets,
    compute_absolute_difference,
)


def main() -> None:
    """Derive the required variation by orchestrating tool calls.

    Steps:
      1. Fetch expected return figures for 2013 and 2012 via the database
         abstraction tool.
      2. Compute their absolute difference using a separate arithmetic tool.
    """
    parser = argparse.ArgumentParser(
        description=(
            "Compute the variation in expected return on plan assets "
            "between 2013 and 2012 using the provided tools."
        )
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Tool-based reasoning chain
    # ------------------------------------------------------------------
    value_2013 = get_expected_return_on_plan_assets(2013)
    value_2012 = get_expected_return_on_plan_assets(2012)

    variation = compute_absolute_difference(value_2013, value_2012)

    # Persist the final answer so the evaluation harness can pick it up
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(variation))


if __name__ == "__main__":
    main()