import argparse
from tools_augmented import (
    find_change_id_for_year,
    get_headline_change_amount,
    get_cause_ids_by_keyword,
    get_breakdown_amount,
)


def compute_percentage(total: float, part: float) -> float:
    """Helper – return *part* as a percentage of *total* (one-decimal precision)."""
    if total == 0:
        raise ZeroDivisionError("Total value is zero – cannot compute percentage.")
    return round((part / total) * 100, 1)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Derive what portion of the 2003 increase in net cash used in "
            "investing activities is attributable to construction expenditures "
            "using the augmented database & tool layer."
        )
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    YEAR = 2003
    KEYWORD = "construction"  # the causal driver we care about

    # --- Hop 1: locate the headline record for 2003 that represents an *increase*.
    change_id = find_change_id_for_year(YEAR, direction="increase")

    # --- Hop 2: read the absolute headline amount for that change.
    headline_amount = get_headline_change_amount(change_id)

    # --- Hop 3 & 4: identify relevant cause IDs and aggregate their amounts.
    construction_cause_ids = get_cause_ids_by_keyword(KEYWORD)
    construction_total = 0.0
    for cid in construction_cause_ids:
        try:
            construction_total += get_breakdown_amount(change_id, cid)
        except ValueError:
            # The cause exists in the catalogue but is not linked to this year – skip.
            continue

    # --- Hop 5: compute the contribution percentage.
    percentage = compute_percentage(headline_amount, construction_total)

    # Format as per expected output.
    answer_str = f"{percentage}%"

    # Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
