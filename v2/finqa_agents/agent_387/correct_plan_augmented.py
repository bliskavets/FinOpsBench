import argparse
from tools_augmented import (
    list_reporting_period_end_dates,
    list_home_equity_product_codes,
    get_home_equity_notional,
)


def calculate_percentage(total: float, part: float) -> str:
    """Return *part* expressed as a percentage of *total*, rounded to one
    decimal place and formatted with a trailing percent sign."""
    if total == 0:
        raise ZeroDivisionError("Total amount is zero; cannot compute percentage.")
    pct = round(part / total * 100, 1)
    # Strip trailing .0 if the value is an integer like 50.0 → "50%"
    if pct.is_integer():
        return f"{int(pct)}%"
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover available period-end dates and locate 2015-12-31.
    # ------------------------------------------------------------------
    period_dates = list_reporting_period_end_dates()
    target_date = None
    for d in period_dates:
        if d == "2015-12-31":
            target_date = d
            break
    if target_date is None:
        raise ValueError("Required reporting date 2015-12-31 not found in DB")

    # ------------------------------------------------------------------
    # 2. Enumerate product codes belonging to the home-equity portfolio.
    # ------------------------------------------------------------------
    product_codes = list_home_equity_product_codes()

    # ------------------------------------------------------------------
    # 3. Fetch notionals for each product and compute totals.
    # ------------------------------------------------------------------
    total_portfolio = 0.0
    heloc_notional = 0.0
    for code in product_codes:
        notional = get_home_equity_notional(target_date, code)
        total_portfolio += notional
        if code.upper() == "HELOC":
            heloc_notional = notional

    # Sanity check: ensure we did capture HELOC figure.
    if heloc_notional == 0.0:
        raise ValueError("HELOC notional not found for the target date; data integrity issue.")

    # ------------------------------------------------------------------
    # 4. Calculate the required percentage.
    # ------------------------------------------------------------------
    answer = calculate_percentage(total_portfolio, heloc_notional)

    # ------------------------------------------------------------------
    # 5. Persist answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
