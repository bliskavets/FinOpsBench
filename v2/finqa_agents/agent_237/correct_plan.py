import argparse

from tools import (
    list_valuation_allowance_periods,
    get_period_id,
    get_valuation_allowance_balance_by_id,
)


def find_label(target_year_suffix: str) -> str:
    """Return the first period label that ends with a given year suffix.

    Example: target_year_suffix="2014"  ->  "balance at may 31 2014"
    This makes the code resilient to potential wording changes as long as the
    year stays the same.
    """
    periods = list_valuation_allowance_periods()
    for p in periods:
        if p.strip().endswith(target_year_suffix):
            return p
    raise ValueError(f"No period label found that ends with '{target_year_suffix}'")


def compute_net_change_2014_to_2015() -> int:
    """Compute balance(2015) – balance(2014) using only the exposed tools."""
    # Locate the two period labels dynamically.
    label_2014 = find_label("2014")
    label_2015 = find_label("2015")

    # Retrieve their primary-key ids.
    id_2014 = get_period_id(label_2014)
    id_2015 = get_period_id(label_2015)

    # Retrieve the balances (signed integers, in thousands).
    bal_2014 = get_valuation_allowance_balance_by_id(id_2014)
    bal_2015 = get_valuation_allowance_balance_by_id(id_2015)

    # Net change between the two dates.
    return bal_2015 - bal_2014


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    net_change = compute_net_change_2014_to_2015()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
