import argparse

# Import the abstractions ("tools") that wrap the database
from tools import (
    get_repurchase_shares_million,
    get_repurchase_cost_million,
)


def compute_average_price(year: int) -> float:
    """Return the average per-share repurchase price for *year*.

    The calculation is:
        average price ($/share) = aggregate cost (USD millions) /
                                  shares repurchased (millions)
    This keeps the units consistent and directly yields USD per share.
    """

    shares_mil = get_repurchase_shares_million(year)
    cost_mil = get_repurchase_cost_million(year)

    if shares_mil == 0:
        raise ZeroDivisionError(f"No shares repurchased in {year}; cannot compute price.")

    return cost_mil / shares_mil


# ---------------------------------------------------------------------------
# CLI entry-point (required by the evaluation harness)
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Correct plan that uses the provided tools to answer the question."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # The question specifically asks: "What was the average stock price in 2019? ($)"
    year_of_interest = 2019

    avg_price = compute_average_price(year_of_interest)

    # Format to two decimal places, matching financial-report style.
    answer_str = f"{avg_price:.2f}"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()