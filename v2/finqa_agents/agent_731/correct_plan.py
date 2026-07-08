import argparse
import math

from tools import (
    get_contribution_amount_for_plan,
    get_total_contributions_for_year,
)

def pension_percent_of_total(year: int = 2017) -> str:
    """Compute the percentage of pension‐plan contributions out of the total.

    The function retrieves the pension contribution and the total contribution
    for the requested year via the dedicated tools.  It then divides the two
    figures and applies an *upward* rounding to a single decimal place so that
    any non-zero hundredths push the first decimal digit up (e.g. 23.02 → 23.1).
    The formatted percentage string (e.g. "23.1%") is returned.
    """
    pension_thousands = get_contribution_amount_for_plan(year, "pension plan")
    total_thousands = get_total_contributions_for_year(year)

    if total_thousands == 0:
        raise ValueError(f"Total contributions for {year} are zero; cannot compute percentage.")

    raw_percent = pension_thousands / total_thousands * 100.0
    rounded_percent = math.ceil(raw_percent * 10) / 10  # upward rounding to 1 decimal

    return f"{rounded_percent:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the 2017 pension-to-total percentage")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = pension_percent_of_total(2017)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
