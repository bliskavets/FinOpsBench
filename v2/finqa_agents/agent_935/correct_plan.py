import argparse
from typing import List

# Import the high-level abstractions that hide the underlying DB
from tools import (
    get_operating_cash,
    get_investing_cash,
    get_financing_cash,
)

# ---------------------------------------------------------------------------
# Helper utilities (pure Python, no DB access here)
# ---------------------------------------------------------------------------

def gather_2019_cash_subtotals() -> List[float]:
    """Collect the three component cash-flow subtotals for 2019.

    The logic purposefully calls three *separate* domain-specific tools, each
    returning a single figure.  The caller can then aggregate the subtotals in
    whatever way is appropriate for the analysis.
    """

    operating = get_operating_cash(2019)
    investing = get_investing_cash(2019)
    financing = get_financing_cash(2019)
    return [operating, investing, financing]


def compute_net_change_in_cash(subtotals: List[float]) -> float:
    """Sum the list of cash-flow subtotals and round to one decimal place."""
    return round(sum(subtotals), 1)

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the net change in cash for fiscal 2019 (in millions)."
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    subtotals_2019 = gather_2019_cash_subtotals()
    net_change = compute_net_change_in_cash(subtotals_2019)

    with open(args.output, "w") as fh:
        fh.write(str(net_change))


if __name__ == "__main__":
    main()
