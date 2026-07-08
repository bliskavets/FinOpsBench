import argparse

from tools_augmented import (
    get_amortization_years,
    get_expense_id,
    get_yoy_change,
)

# ---------------------------------------------------------------------------
# Human-readable category we are interested in.  The agent itself will not be
# given this exact string; it will have to discover it.  Here, in the *oracle*
# solution, we of course hard-code the correct one so that the test harness
# can verify the environment behaves consistently.
# ---------------------------------------------------------------------------
CATEGORY = "loss on datacenter and related legal fees"
TARGET_FISCAL_YEAR = 2016  # YoY 2016 vs 2015


def compute_2015_datacenter_loss() -> int:
    """Return the 2015 loss on datacenter & related legal fees (USD millions).

    Steps implemented exactly as an agent should perform them via the tools:

    1. Translate *CATEGORY* into its internal primary key (`expense_id`).
    2. Fetch the year-over-year change for fiscal year 2016 (i.e. 2016 vs 2015)
       from the `yoy_changes` table.
    3. Obtain the amortisation period (number of years) for that expense.
    4. Because only *1 / years* of the original loss appears each year, the
       original 2015 amount equals:

           |yoy_change| × amortisation_years

    5. Return the answer as an integer – the question explicitly asks for the
       figure in *millions of dollars*, rounded to the nearest whole number.
    """

    # 1. Resolve the category to an internal key.
    expense_id = get_expense_id(CATEGORY)
    if expense_id is None:
        raise RuntimeError(f"Expense category not found: {CATEGORY!r}")

    # 2. Retrieve the YoY change (signed value, in million USD).
    yoy_change = get_yoy_change(expense_id, TARGET_FISCAL_YEAR)
    if yoy_change is None:
        raise RuntimeError(
            f"No YoY change recorded for category {CATEGORY!r} in fiscal year {TARGET_FISCAL_YEAR}"
        )

    # 3. Retrieve the amortisation period (defaults to 1 if no schedule).
    amort_years = get_amortization_years(expense_id)

    # 4. Compute the 2015 loss.
    loss_2015_musd = abs(yoy_change) * amort_years

    return int(round(loss_2015_musd))


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – simple script
    parser = argparse.ArgumentParser(description="Correct plan using augmented tools")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_2015_datacenter_loss()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
