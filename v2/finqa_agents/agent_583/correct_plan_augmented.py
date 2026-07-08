import argparse
from typing import List

from tools_augmented import (
    list_businesses,
    get_metric_millions,
    million_to_dollar,
)


def aggregate_pretax_loss(year: int, businesses: List[str]) -> float:
    """Sum the pretax-loss figures (in millions) for *year* across the
    supplied *businesses*."""
    total = 0.0
    for biz in businesses:
        # Every discontinued business has exactly one pretax-loss entry per year
        total += get_metric_millions(biz, year, "pretax_loss")
    return total


def compute_discontinued_loss_improvement(year_newer: int, year_older: int) -> int:
    """Return—**in dollars**—how much the aggregated pretax loss from
    discontinued operations improved from *year_older* to *year_newer*."""
    discontinued = list_businesses(status="discontinued")

    loss_newer_m = aggregate_pretax_loss(year_newer, discontinued)
    loss_older_m = aggregate_pretax_loss(year_older, discontinued)

    delta_m = abs(loss_newer_m - loss_older_m)
    return million_to_dollar(delta_m)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # The question explicitly asks about the change in 2001 relative to 2000.
    answer_dollars = compute_discontinued_loss_improvement(2001, 2000)

    with open(args.output, "w") as f:
        f.write(str(answer_dollars))


if __name__ == "__main__":
    main()
