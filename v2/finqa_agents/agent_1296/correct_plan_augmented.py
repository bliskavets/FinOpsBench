import argparse

from tools_augmented import (
    get_summary_id,
    get_total_by_summary_id,
    get_breakdown_by_summary_id,
    compute_percentage,
)


# ---------------------------------------------------------------------------
#  Helper – orchestrates the multi-hop retrieval chain
# ---------------------------------------------------------------------------

def derive_lt1_percentage_for_long_term_debt_2011() -> str:
    """Return the desired percentage string for the 2011 long-term-debt row.

    Resolution path (multi-hop):
        1) (year, category) → summary_id               – get_summary_id()
        2) summary_id → total obligation              – get_total_by_summary_id()
        3) summary_id + period_code "LT1" → amount    – get_breakdown_by_summary_id()
        4) Compute percentage                         – compute_percentage()
    """
    fiscal_year = 2011
    category_name = "long-term debt"

    # Hop 1 – locate the summary row
    summary_id = get_summary_id(fiscal_year, category_name)
    if summary_id is None:
        raise RuntimeError("Could not locate obligation summary for the requested inputs.")

    # Hop 2 – fetch the total obligations (in millions)
    total_obligation = get_total_by_summary_id(summary_id)

    # Hop 3 – fetch the amount due in <1 year (period code "LT1")
    amount_lt1 = get_breakdown_by_summary_id(summary_id, "LT1")

    # Hop 4 – compute formatted percentage string (e.g., "21.3%")
    percentage = compute_percentage(amount_lt1, total_obligation, precision=1)
    if percentage is None:
        raise RuntimeError("Failed to compute percentage with the retrieved data.")

    return percentage


# ---------------------------------------------------------------------------
#  CLI Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent of 2011 long-term debt contractual obligations due in <1 year (augmented db)."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = derive_lt1_percentage_for_long_term_debt_2011()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
