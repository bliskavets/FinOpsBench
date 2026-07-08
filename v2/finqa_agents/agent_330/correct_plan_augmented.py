import argparse

from tools_augmented import (
    list_tax_components,
    calculate_sum,
    calculate_difference,
    format_percentage,
)


def compute_effective_rate(year: int) -> float:
    """Reconstruct the effective tax rate for *year* by summing components."""
    components = list_tax_components(year)  # {component: pct_value, ...}
    rate = calculate_sum(list(components.values()))
    return rate


def main(output_path: str):
    """Derive how much the effective tax-rate decreased from 2002 → 2003.

    Workflow (multi-hop):
    1. Pull per-component percentages for 2002; sum → effective_rate_2002
    2. Pull per-component percentages for 2003; sum → effective_rate_2003
    3. Compute signed change  (current – previous)  → diff
    4. Format as percentage string with one decimal place.
    5. Persist to *output_path*.
    """
    rate_2002 = compute_effective_rate(2002)
    rate_2003 = compute_effective_rate(2003)

    diff = calculate_difference(rate_2003, rate_2002)  # negative => decrease
    answer = format_percentage(diff, decimals=1)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute change in effective tax rate from 2002 to 2003 using augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
