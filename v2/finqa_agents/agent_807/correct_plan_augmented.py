import argparse
from typing import List

# Import the *augmented* toolset -------------------------------------------------
from tools_augmented import (
    list_repurchase_quarters,
    get_quarterly_repurchase_shares_thousand,
    get_quarterly_repurchase_cost_thousand,
)

###############################################################################
# Helper utilities                                                             #
###############################################################################

def aggregate_yearly_repurchase_figures(year: int) -> tuple[float, float]:
    """Return (shares_million, cost_million) for *year* by summing quarterly data.

    The underlying database stores quarterly numbers in *thousands* of shares /
    USD.  We sum those figures, then scale → millions (÷ 1_000).
    """

    quarters: List[str] = list_repurchase_quarters(year)
    if not quarters:
        raise ValueError(f"No quarterly repurchase data found for {year}.")

    total_shares_thousand: float = 0.0
    total_cost_thousand: float = 0.0

    for q in quarters:
        shares_th = get_quarterly_repurchase_shares_thousand(year, q)
        cost_th = get_quarterly_repurchase_cost_thousand(year, q)
        total_shares_thousand += shares_th
        total_cost_thousand += cost_th

    # Convert to *millions*
    shares_million: float = total_shares_thousand / 1_000.0
    cost_million: float = total_cost_thousand / 1_000.0

    return shares_million, cost_million


def compute_average_price(year: int) -> float:
    """Compute the average per-share repurchase price for *year* (USD)."""
    shares_mil, cost_mil = aggregate_yearly_repurchase_figures(year)

    if shares_mil == 0:
        raise ZeroDivisionError(
            f"Cannot compute average price because zero shares were repurchased in {year}."
        )

    return cost_mil / shares_mil

###############################################################################
# CLI entry-point                                                              #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Correct augmented plan: derive 2019 average repurchase price using quarterly data."
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    year_of_interest: int = 2019
    avg_price: float = compute_average_price(year_of_interest)

    answer_str: str = f"{avg_price:.2f}"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
