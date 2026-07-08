import argparse
from typing import Dict, List

# Import the tools that an agent would have access to
from tools import get_operating_margin, compute_average

# ---------------------------------------------------------------------------
# Hard-coded numerical inputs that are NOT directly exposed through tools yet
# ---------------------------------------------------------------------------
# (Taken from the narrative’s table – the agent will ultimately need other
#  tools to surface these, but our reference solution can embed them.)
_NET_SALES: Dict[int, float] = {
    2011: 7_463,  # in millions USD
    2012: 7_457,
    2013: 7_757,
}

_BACKLOG: Dict[int, float] = {
    2011: 14_400,  # in millions USD
    2012: 14_700,
    2013: 15_000,
}


# ---------------------------------------------------------------------------
# Reference computation (mirrors the logic used in ``initial_solution.py``)
# ---------------------------------------------------------------------------

def average_operating_margin(years: List[int]) -> float:
    """Return the simple arithmetic mean of reported operating margins."""
    margins = [get_operating_margin(y) for y in years]
    return compute_average(margins)


def average_backlog_to_sales_ratio(years: List[int]) -> float:
    """Return the mean of (backlog ÷ net-sales) ratios for *years*."""
    ratios = [_BACKLOG[y] / _NET_SALES[y] for y in years]
    return compute_average(ratios)


def adjusted_margin(years: List[int]) -> float:
    """Economic margin after subtracting 3× capital-intensity adjustment."""
    avg_margin = average_operating_margin(years)
    avg_b2s = average_backlog_to_sales_ratio(years)
    return avg_margin - 3 * avg_b2s


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    years = [2011, 2012, 2013]
    econ_margin = adjusted_margin(years)

    # Format to one decimal place followed by a percent sign
    answer = f"{round(econ_margin, 1)}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()