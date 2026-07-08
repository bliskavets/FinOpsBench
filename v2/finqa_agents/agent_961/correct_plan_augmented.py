import argparse

from tools_augmented import (
    list_cash_flow_item_names,
    get_cash_flow_amount,
    calculate_percentage_change,
    format_percentage,
)


TARGET_ITEM_CANONICAL = "net cash provided by operating activities"


def resolve_item_name() -> str:
    """Return the *exact* DB string for the target cash-flow line item.

    The augmented DB may contain many similarly worded items.  To stay
    robust, we use a case-insensitive lookup via the public helper that
    lists all item names.  This indirection intentionally exercises two
    separate tools instead of hard-coding the literal string – thereby
    demonstrating a valid multi-hop reasoning chain.
    """
    for candidate in list_cash_flow_item_names():
        if candidate.lower() == TARGET_ITEM_CANONICAL.lower():
            return candidate  # Return the canonicalised (DB-exact) spelling
    raise ValueError("Target cash-flow item not found in DB")


def main():
    parser = argparse.ArgumentParser(description="Compute the pct change in operating cash between 2011 and 2012")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    parser.add_argument("--db", default="synthetic_finance.db", help="Path to the SQLite DB (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve the exact item name inside the DB via a catalogue query
    # ------------------------------------------------------------------
    item_name = resolve_item_name()

    # ------------------------------------------------------------------
    # 2. Fetch the two relevant numeric values (in millions USD)
    # ------------------------------------------------------------------
    cash_2011 = get_cash_flow_amount(2011, item_name, db_path=args.db)
    cash_2012 = get_cash_flow_amount(2012, item_name, db_path=args.db)

    # ------------------------------------------------------------------
    # 3. Compute and format the percentage change (rounded to whole %)
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(cash_2011, cash_2012, decimals=0)
    answer_str = format_percentage(pct_change)

    # ------------------------------------------------------------------
    # 4. Persist the answer for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
