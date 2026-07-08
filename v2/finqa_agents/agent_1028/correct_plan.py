import argparse

from tools import get_expense_yoy_change, get_amortization_years

CATEGORY = "loss on datacenter and related legal fees"


def calculate_2015_datacenter_loss() -> int:
    """Compute the 2015 loss on datacenter and related legal fees (USD m).

    Logic:
    1. Fetch the 2016 vs 2015 year-over-year change for the expense line.
       The database stores this value as a *signed* amount (negative means an
       expense decrease from 2015 to 2016, positive means an increase).
    2. Fetch the amortisation period for this category.  The scenario tells us
       the loss is recognised over several years; the DB captures that number
       of years.
    3. The 2015 amount equals |yoy_change| multiplied by the amortisation
       period because only one year’s share of the original loss appears in
       2016.
    """
    yoy_change = get_expense_yoy_change(CATEGORY)
    if yoy_change is None:
        raise RuntimeError(f"No YoY change found for category: {CATEGORY!r}")

    amort_years = get_amortization_years(CATEGORY)
    if amort_years is None:
        amort_years = 1  # defensive, though tools default to 1 already

    loss_2015 = abs(yoy_change) * amort_years

    return int(round(loss_2015))


def main() -> None:
    parser = argparse.ArgumentParser(description="Calculate correct answer for the synthetic environment (basic DB)")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = calculate_2015_datacenter_loss()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()