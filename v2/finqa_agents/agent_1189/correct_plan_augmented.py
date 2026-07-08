import argparse

from tools_augmented import (
    get_primary_us_pension_plan_name,
    get_plan_id_by_name,
    get_expected_return_on_plan_assets,
    compute_absolute_difference,
)


def main() -> None:
    """Compute the variation in expected return (millions) between 2013 and 2012
    for the company’s primary U.S. pension plan using the *augmented* tool-set.

    Multi-hop reasoning path implemented:
      1. Obtain the canonical plan *name* via helper (so the code need not hard-
         code the string itself).
      2. Convert that human name → internal *plan_id*.
      3. Fetch the expected-return figures for 2013 and 2012 separately.
      4. Compute the absolute difference between the two signed integers.
    """
    parser = argparse.ArgumentParser(
        description=(
            "Derive the variation in expected return on plan assets between "
            "2013 and 2012 for the primary U.S. pension plan using the "
            "augmented synthetic environment tools."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer (integer) will be written",
    )
    args = parser.parse_args()

    # ── Step 1: identify the plan of interest ────────────────────────────────
    plan_name: str = get_primary_us_pension_plan_name()

    # ── Step 2: translate plan name → plan_id ────────────────────────────────
    plan_id: int = get_plan_id_by_name(plan_name)

    # ── Step 3: fetch year-specific expected returns ─────────────────────────
    expected_2013: int = get_expected_return_on_plan_assets(plan_id, 2013)
    expected_2012: int = get_expected_return_on_plan_assets(plan_id, 2012)

    # ── Step 4: compute absolute variation ──────────────────────────────────
    variation: int = compute_absolute_difference(expected_2013, expected_2012)

    # ── Persist answer for the evaluation harness ───────────────────────────
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(variation))


if __name__ == "__main__":
    main()
