import argparse
from decimal import Decimal, ROUND_HALF_UP, getcontext

from tools_augmented import (
    get_narrative_growth_percent,
    get_sales_transactions,
    get_usd_conversion_rate,
)

# Increase precision so intermediate rounding does not affect final answer
getcontext().prec = 12  # ample for the magnitudes we deal with

SEGMENT_EPS = "Engineered Products and Solutions"
SEGMENT_TCS = "Transportation and Construction Solutions"
START_YEAR = 2015
END_YEAR = 2016


def decimal_from_float(value: float) -> Decimal:
    """Convert a python float to Decimal using str() to avoid binary artefacts."""
    return Decimal(str(value))


def aggregate_sales_usd(segment_name: str, year: int) -> Decimal:
    """Sum *all* sales transactions for a segment/year converting into USD."""
    transactions = get_sales_transactions(segment_name, year)
    if not transactions:
        raise RuntimeError(f"No transactions found for segment '{segment_name}' in {year}.")

    total = Decimal(0)
    for _quarter, currency, amount in transactions:
        rate = get_usd_conversion_rate(currency, year)
        if rate is None:
            raise RuntimeError(f"Missing FX rate for {currency} in {year}.")
        total += decimal_from_float(amount) * decimal_from_float(rate)
    return total


def compute_growth_pct(start_value: Decimal, end_value: Decimal) -> Decimal:
    """Return ((end - start) / start) * 100 as Decimal."""
    if start_value == 0:
        raise ValueError("Start value for growth calculation cannot be zero.")
    return (end_value - start_value) / start_value * Decimal(100)


def format_pct(value: Decimal) -> str:
    """Round to two decimals (half-up) and append '%' sign."""
    return f"{value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()

    # 1. EPS growth (%) comes directly from the narrative
    eps_growth_float = get_narrative_growth_percent(SEGMENT_EPS, START_YEAR, END_YEAR)
    if eps_growth_float is None:
        raise RuntimeError("Narrative growth percentage for EPS not found in DB.")
    eps_growth = decimal_from_float(eps_growth_float)  # already percent value

    # 2. Compute TCS growth from raw quarterly transactions (multi-hop)
    tcs_sales_start = aggregate_sales_usd(SEGMENT_TCS, START_YEAR)
    tcs_sales_end = aggregate_sales_usd(SEGMENT_TCS, END_YEAR)

    tcs_growth = compute_growth_pct(tcs_sales_start, tcs_sales_end)

    # 3. Difference – "how bigger is" EPS growth compared to TCS growth
    difference = eps_growth - tcs_growth

    answer = format_pct(difference)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
