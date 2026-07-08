import argparse
from typing import List

from tools import (
    list_trade_receivable_line_items,
    get_trade_receivable_amount,
    calculate_percentage_change,
)


def _locate_total_trade_receivables_net(candidates: List[str]) -> str:
    """Return the canonical DB identifier for *Total Trade Receivables – Net*.

    The synthetic DB exposes machine-friendly identifiers (e.g.
    ``total_trade_receivables_net``).  Instead of hard-coding the exact string
    we look it up heuristically so the script remains resilient if the precise
    snake-case varies slightly across DB versions.
    """
    normalized_target = [
        "total trade receivables net",  # human readable form
        "total_trade_receivables_net",  # common snake_case form
    ]

    for candidate in candidates:
        norm = candidate.lower().replace("_", " ").strip()
        if norm in normalized_target:
            return candidate  # exact/near-exact match found

    # Fallback: any identifier that *contains* the 4 relevant keywords.
    for candidate in candidates:
        norm = candidate.lower()
        if all(word in norm for word in ("total", "trade", "receivables", "net")):
            return candidate

    raise RuntimeError("Could not locate the canonical identifier for 'total trade receivables net'.")


def format_percentage(val: float) -> str:
    """Round to nearest whole percent and add the '%' sign (e.g., -5%)."""
    return f"{int(round(val))}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the % change in Total Trade Receivables Net from 2015 to 2016 using provided tools.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover the canonical line-item identifier via the helper tool.
    # ------------------------------------------------------------------
    all_items = list_trade_receivable_line_items()
    target_item = _locate_total_trade_receivables_net(all_items)

    # ------------------------------------------------------------------
    # 2. Retrieve the amounts for the two fiscal years of interest.
    # ------------------------------------------------------------------
    amount_2016 = get_trade_receivable_amount(target_item, 2016)
    amount_2015 = get_trade_receivable_amount(target_item, 2015)

    if amount_2016 is None or amount_2015 is None:
        raise RuntimeError("Required data missing from synthetic database.")

    # ------------------------------------------------------------------
    # 3. Compute the year-over-year percentage change.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(amount_2016, amount_2015)
    answer = format_percentage(pct_change)

    # ------------------------------------------------------------------
    # 4. Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
