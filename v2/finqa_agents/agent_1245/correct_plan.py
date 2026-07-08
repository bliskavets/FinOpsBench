import argparse
from tools import list_all_contractual_obligation_categories, get_amount_for_category_and_timeframe


def find_total_category_name() -> str:
    """Return the category that represents the grand total contractual obligations.

    Because we do not know the exact spelling a-priori, inspect the available
    categories and choose the one that contains the words "total" and
    "contractual obligations" (case-insensitive).  Raise if none / ambiguous.
    """
    candidates = []
    for cat in list_all_contractual_obligation_categories():
        low = cat.lower()
        if "total" in low and "contractual" in low and "obligation" in low:
            candidates.append(cat)

    if len(candidates) == 0:
        raise RuntimeError("Could not locate the total contractual obligations row in DB.")
    if len(candidates) > 1:
        # If multiple candidates match, fall back to exact match preference, otherwise error
        exact = [c for c in candidates if c.strip().lower() == "total contractual obligations"]
        if len(exact) == 1:
            return exact[0]
        raise RuntimeError(f"Ambiguous total row candidates: {candidates}")
    return candidates[0]


def compute_percentage_less_than_one_year(category: str) -> float:
    total_amount = get_amount_for_category_and_timeframe(category, "total")
    due_lt_1y = get_amount_for_category_and_timeframe(category, "less_than_1_year")

    if total_amount in (None, 0):
        raise ValueError("Invalid or zero total amount – cannot compute percentage.")
    if due_lt_1y is None:
        raise ValueError("No <1-year amount found for category.")

    return (due_lt_1y / total_amount) * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    total_category = find_total_category_name()
    pct = compute_percentage_less_than_one_year(total_category)

    answer = f"{pct:.2f}%"  # Format to two decimal places

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()