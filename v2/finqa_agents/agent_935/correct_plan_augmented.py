import argparse
from typing import List

from tools_augmented import (
    list_categories_for_year,
    get_cash_flow_amount,
    sum_cash_flows,
)

# ---------------------------------------------------------------------------
# Helper utilities that implement a multi-hop retrieval strategy
# ---------------------------------------------------------------------------

def discover_relevant_categories(year: int) -> List[str]:
    """Heuristically discover the three high-level cash-flow categories that
    drive the *net change in cash* figure.

    Strategy (multi-hop):
        1. Ask the DB which categories have *any* figure for the chosen year.
        2. Keep only those whose textual description
           – begins with "net cash" **and**
           – contains the word "activities" (to exclude decoys such as
             "foreign currency effect", "capital expenditures", etc.).
    """

    all_categories = list_categories_for_year(year)

    def _is_primary_cash_change(label: str) -> bool:
        label_lc = label.lower()
        return label_lc.startswith("net cash") and "activities" in label_lc

    primary = [c for c in all_categories if _is_primary_cash_change(c)]

    # Sanity-check: we expect exactly the three canonical buckets
    if len(primary) != 3:
        raise RuntimeError(
            f"Expected 3 primary cash-flow categories, found {len(primary)}: {primary}"
        )
    return primary


def compute_net_change(year: int) -> float:
    """Compute the net change in cash for *year* (in millions)."""

    categories = discover_relevant_categories(year)

    # Individually fetch each amount (another tool hop per category)
    amounts = [get_cash_flow_amount(cat, year) for cat in categories]

    # Aggregate via the dedicated helper (one more tool call)
    net_change = sum_cash_flows(categories, year)

    # The *sum_cash_flows* function already rounds to 1-decimal precision.
    return net_change


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2019 net change in cash (in millions) using the augmented tool-set."
    )
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    answer = compute_net_change(2019)

    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
