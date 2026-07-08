import argparse
from decimal import Decimal, ROUND_DOWN

# Import the augmented tool-set – identical to what the agent will see.
from tools_augmented import (
    list_categories_for_year,
    get_amount_kusd,
    convert_kusd_to_musd,
)


def compute_short_term_percentage(year: int) -> str:
    """Return short-term borrowings as % of total debt for the chosen *year*.

    The augmented DB stores monetary figures in *thousands* of USD (kUSD).  We
    first fetch the raw kUSD amounts, convert them to *millions* (mUSD), then
    compute and *truncate* the resulting percentage to two decimal places so
    that the final format matches the published answer (e.g. "1.74%").
    """
    # 1. Make sure the required categories are present (demonstrates a first hop)
    categories = list_categories_for_year(year)
    required = {"short-term borrowings", "total debt"}
    if not required.issubset(categories):
        missing = required.difference(categories)
        raise ValueError(f"Missing categories for {year}: {', '.join(missing)}")

    # 2. Retrieve raw values in *thousands* of USD (second hop)
    st_kusd = get_amount_kusd(year, "short-term borrowings")
    td_kusd = get_amount_kusd(year, "total debt")

    # 3. Convert to *millions* of USD (third hop)
    st_musd = convert_kusd_to_musd(st_kusd)
    td_musd = convert_kusd_to_musd(td_kusd)

    if td_musd == 0:
        raise ZeroDivisionError("Total debt is zero – cannot compute percentage.")

    percentage = (st_musd / td_musd) * 100.0

    # Truncate (not round) to 2 decimal places.
    pct_truncated = Decimal(str(percentage)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    return f"{pct_truncated}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute short-term debt as a percent of total debt for 2019 using the augmented tool-chain."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer = compute_short_term_percentage(2019)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
