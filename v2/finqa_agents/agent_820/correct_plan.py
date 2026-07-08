import argparse
import pathlib

# Import tools that provide abstraction over the database
from tools import (
    list_contractual_categories,
    get_category_total_amount,
    get_overall_contractual_obligations_total,
)


# ---------------------------------------------------------------------------
# Helper functions implementing a deterministic, multi-step reasoning chain
# ---------------------------------------------------------------------------

def identify_long_term_debt_category() -> str:
    """Return the exact category name that corresponds to long-term debt.

    We look it up dynamically instead of hard-coding the string so that the
    logic is resilient to future wording tweaks in the database contents."""
    for name in list_contractual_categories():
        lowered = name.lower().replace(" ", "")
        if lowered.startswith("long-termdebt") and "interest" in lowered:
            return name
    raise ValueError("Could not find the long-term debt category in the DB.")


def compute_percentage(part: float, whole: float) -> str:
    """Return a rounded whole-number percentage string like '81%'."""
    if whole == 0:
        raise ZeroDivisionError("Total contractual obligations is zero.")
    pct = round(part / whole * 100)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where answer will be written")
    args = parser.parse_args()

    # Step 1: discover the proper category label for long-term debt
    long_term_label = identify_long_term_debt_category()

    # Step 2: pull numeric amounts via the provided tools
    long_term_total = get_category_total_amount(long_term_label)

    # Step 3: obtain the overall contractual obligations total (could also be
    # fetched via get_category_total_amount('total'), but we purposefully use
    # the specialised helper to demonstrate multi-hop access).
    overall_total = get_overall_contractual_obligations_total()

    # Step 4: compute the share as a percentage
    answer = compute_percentage(long_term_total, overall_total)

    # Persist the answer
    pathlib.Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
