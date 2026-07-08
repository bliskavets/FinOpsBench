import argparse
from typing import List

# Import the public tools that the agent will also have access to.
from tools import (
    list_available_derivative_categories,
    list_years_for_category,
    get_net_derivative_receivable,
    compute_ratio,
)


# ---------------------------------------------------------------------------
# Helper utilities local to this plan (not part of the public tool interface)
# ---------------------------------------------------------------------------

def _select_category(name_fragment: str, categories: List[str]) -> str:
    """Return the *single* category whose name contains the given fragment (case‐insensitive).

    Raises:
        ValueError – if no or multiple matches are found.  That would indicate
        the database contents are not what we expect for the task.
    """
    matches = [c for c in categories if name_fragment.lower() in c.lower()]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one match for fragment '{name_fragment}', got {matches}."
        )
    return matches[0]


# ---------------------------------------------------------------------------
# Main plan – executes the logical steps needed to reach the final answer.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that uses the available tools to compute the desired ratio."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    # 1. Discover what derivative categories exist.
    categories = list_available_derivative_categories()

    # 2. Pick the category that corresponds to *foreign exchange* receivables.
    fx_category = _select_category("foreign exchange", categories)

    # 3. Verify that we have the two target years (2016 and 2015) present.
    years = list_years_for_category(fx_category)
    if not {2016, 2015}.issubset(years):
        raise ValueError("Database is missing required years 2016 and/or 2015 for FX category.")

    # 4. Fetch the numeric values.
    value_2016 = get_net_derivative_receivable(fx_category, 2016)
    value_2015 = get_net_derivative_receivable(fx_category, 2015)

    # 5. Compute the ratio and format as a string with two decimal places.
    ratio = compute_ratio(value_2016, value_2015, rounding=2)
    answer = f"{ratio:.2f}"

    # 6. Persist the result so that the evaluation harness can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
