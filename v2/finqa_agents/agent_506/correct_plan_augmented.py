import argparse

from tools_augmented import (
    list_benefit_ids_for_year,
    fetch_benefit_amount,
    would_impact_effective_rate,
)

def compute_percentage(year: int) -> str:
    """Return the percentage (as a string like "85%") of unrecognised tax
    benefits that would impact the effective tax rate if recognised for the
    specified fiscal year.
    The calculation is done *manually* via the granular tools so that every
    intermediate hop is explicit (benefit-IDs → filter by impact → amounts)."""

    benefit_ids = list_benefit_ids_for_year(year)
    if not benefit_ids:
        raise ValueError(f"No benefit records found for year {year}.")

    total_amount = 0.0
    impacting_amount = 0.0

    for bid in benefit_ids:
        amount = fetch_benefit_amount(bid)
        total_amount += amount
        if would_impact_effective_rate(bid):
            impacting_amount += amount

    if total_amount == 0:
        raise ZeroDivisionError("Total amount of unrecognised tax benefits is zero; cannot compute percentage.")

    percent = (impacting_amount / total_amount) * 100.0

    # Clean integer formatting if no decimal part is needed
    return f"{int(percent)}%" if percent.is_integer() else f"{percent:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of tax benefits impacting ETR for 2010 and save it.")
    parser.add_argument("--output", required=True, help="File path where the answer should be written.")
    args = parser.parse_args()

    answer = compute_percentage(2010)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
