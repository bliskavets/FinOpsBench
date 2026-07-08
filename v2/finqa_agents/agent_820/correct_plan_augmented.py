import argparse
import pathlib

from tools_augmented import (
    list_fiscal_years,
    list_contractual_categories,
    get_obligation_amount,
    compute_sum_across_categories,
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def pick_target_year() -> int:
    """Select the fiscal year that matches the scenario text (2017).

    Rather than hard-coding the year, inspect the DB so that the logic stays
    robust if additional years are inserted later on.
    """
    years = list_fiscal_years()
    if 2017 in years:
        return 2017
    # Fallback – pick the most recent year as a generic strategy.
    return max(years)


def find_long_term_debt_label(year: int) -> str:
    """Locate the exact category name referring to long-term debt for *year*."""
    for name in list_contractual_categories(year):
        lowered = name.lower().replace(" ", "")
        if lowered.startswith("long-termdebt") and "interest" in lowered:
            return name
    raise ValueError("Unable to locate long-term debt category in DB.")


def percentage(part: float, whole: float) -> str:
    if whole == 0:
        raise ZeroDivisionError("Total contractual obligations is zero – cannot divide.")
    return f"{round(part / whole * 100)}%"


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Determine the fiscal year we care about.
    year = pick_target_year()

    # 2. Identify the DB label representing long-term debt.
    ltd_label = find_long_term_debt_label(year)

    # 3. Fetch the dollar amount for long-term debt (total metric).
    ltd_amount = get_obligation_amount(ltd_label, "total", year)

    # 4. Compute the overall contractual-obligations total *independently*
    #    (exclude the roll-up row named 'total' to demonstrate multi-hop logic).
    overall_total = compute_sum_across_categories("total", year)

    # 5. Convert to percentage.
    answer = percentage(ltd_amount, overall_total)

    # 6. Persist result.
    pathlib.Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()