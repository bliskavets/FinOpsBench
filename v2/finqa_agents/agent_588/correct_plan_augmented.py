import argparse

# Import high-level helper functions ("tools") that shield us from raw SQL
from tools_augmented import (
    get_reported_aoci,
    get_unrecognized_pension_items,
    calculate_total_balance,
)


def compute_percentage_without_unrecognized(year: int) -> float:
    """Return how much higher AOCI would be (in %) if unrecognized losses/costs were excluded."""

    # 1. Obtain the originally reported accumulated OCI figure for the year.
    reported_aoci = get_reported_aoci(year)

    # 2. Fetch the individual unrecognized pension-related components (these are
    #    stored as *separate* rows in the augmented DB).
    unrecognized_items = get_unrecognized_pension_items(year)  # Dict[str, float]

    # 3. Aggregate those separate line items into one combined amount.
    unrecognized_total = calculate_total_balance(list(unrecognized_items.keys()), year)

    # 4. Hypothetical AOCI if those unrecognized amounts were excluded.
    hypothetical_aoci = reported_aoci - unrecognized_total  # minus (negative) ⇒ addition

    # 5. Compute percentage difference, rounded to two decimals for reporting.
    percent_higher = (hypothetical_aoci - reported_aoci) / reported_aoci * 100
    return round(percent_higher, 2)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage increase in AOCI absent unrecognized losses/costs."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # The target question explicitly concerns fiscal year 2008.
    pct = compute_percentage_without_unrecognized(2008)

    # Write the answer with a trailing percent sign (e.g., "46.29%")
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"{pct}%")


if __name__ == "__main__":
    main()
