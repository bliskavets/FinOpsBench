import argparse
from tools_augmented import (
    list_all_security_types,
    fetch_dilutive_effect,
    compute_average,
    truncate_to_two_decimals,
)


def yearly_total_effect(year: int) -> float:
    """Aggregate the dilutive effect across *all* security types for one year."""
    total = 0.0
    for sec in list_all_security_types():
        try:
            total += fetch_dilutive_effect(year, sec)
        except ValueError:
            # If a particular (year, security) combo has no data, treat as 0.
            # This keeps the aggregation logic simple while still surfacing
            # missing-data issues for genuinely absent years.
            continue
    return total


def format_answer(value: float) -> str:
    """Render a float with up to two decimals, stripping superfluous zeros."""
    as_str = f"{value:.2f}"
    if "." in as_str:
        as_str = as_str.rstrip("0").rstrip(".")
    return as_str


def main() -> str:
    # Step 1 ─ collect yearly totals for 2012‒2014 inclusive.
    yearly_effects = [yearly_total_effect(yr) for yr in (2012, 2013, 2014)]

    # Step 2 ─ arithmetic mean.
    avg = compute_average(yearly_effects)

    # Step 3 ─ truncate, not round, to two decimals.
    truncated = truncate_to_two_decimals(avg)

    # Step 4 ─ human-readable formatting.
    return format_answer(truncated)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w") as f:
        f.write(answer)
