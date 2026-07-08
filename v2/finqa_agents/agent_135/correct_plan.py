import argparse
from decimal import Decimal, ROUND_HALF_UP

# Import the high-level tools exposed to the future agent
from tools import (
    get_growth_percent,
    get_third_party_sales,
)

def compute_percentage_growth(start_value: float, end_value: float) -> Decimal:
    """Return ((end-start)/start)*100 as a Decimal with sufficient precision."""
    if start_value == 0:
        raise ValueError("Start value for growth calculation cannot be zero.")
    return (Decimal(end_value) - Decimal(start_value)) / Decimal(start_value) * Decimal(100)


def format_percentage(value: Decimal) -> str:
    """Round to two decimals (half-up) and append % sign."""
    return f"{value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Engineered Products & Solutions (EPS): narrative gives growth %
    # ------------------------------------------------------------------
    eps_growth_pct = get_growth_percent(
        "Engineered Products and Solutions", 2015, 2016
    )
    if eps_growth_pct is None:
        raise RuntimeError("Narrative growth % for EPS segment missing in DB.")

    eps_growth = Decimal(eps_growth_pct)  # already a percentage value

    # ------------------------------------------------------------------
    # 2. Transportation & Construction Solutions (TCS): derive from sales
    # ------------------------------------------------------------------
    tcs_2015_sales = get_third_party_sales("Transportation and Construction Solutions", 2015)
    tcs_2016_sales = get_third_party_sales("Transportation and Construction Solutions", 2016)

    if tcs_2015_sales is None or tcs_2016_sales is None:
        raise RuntimeError("Sales figures for TCS segment missing in DB.")

    tcs_growth = compute_percentage_growth(tcs_2015_sales, tcs_2016_sales)

    # ------------------------------------------------------------------
    # 3. Difference: “how bigger is” EPS growth compared to TCS growth
    # ------------------------------------------------------------------
    growth_difference = eps_growth - tcs_growth  # both already % values

    answer_str = format_percentage(growth_difference)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
