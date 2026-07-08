import argparse
from tools_augmented import (
    get_company_id,
    get_expense_type_id,
    get_functional_currency,
    get_historical_expense_millions_usd,
    get_forecast_expense_thousands_local,
    get_fx_rate_to_usd,
    convert_thousands_to_millions,
    convert_local_to_usd,
    calculate_growth_rate,
)


def main() -> str:
    """Derive the expected growth rate in amortization expense for FY-2010
    vs. FY-2009 using ONLY the exposed augmented tools.
    """
    # ------------------------------------------------------------------
    # 1) Resolve canonical identifiers the rest of the plan relies on.
    # ------------------------------------------------------------------
    company_name = "Analog Devices"
    expense_label = "Amortization – Intangibles"

    company_id = get_company_id(company_name)
    expense_type_id = get_expense_type_id(expense_label)

    # ------------------------------------------------------------------
    # 2) Gather the historical baseline figure (FY-2009, USD-millions).
    # ------------------------------------------------------------------
    hist_2009_mil_usd = get_historical_expense_millions_usd(
        company_id, 2009, expense_type_id
    )

    # ------------------------------------------------------------------
    # 3) Retrieve the forecast figure for FY-2010 (thousands, *local*).
    # ------------------------------------------------------------------
    fcast_2010_thou_local = get_forecast_expense_thousands_local(
        company_id, 2010, expense_type_id
    )

    # Convert thousands → millions (still local currency).
    fcast_2010_mil_local = convert_thousands_to_millions(fcast_2010_thou_local)

    # ------------------------------------------------------------------
    # 4) Convert the forecast amount to USD using the appropriate FX rate.
    # ------------------------------------------------------------------
    functional_ccy = get_functional_currency(company_id)
    fx_rate = get_fx_rate_to_usd(functional_ccy, 2010)  # 1 ccy → ? USD

    fcast_2010_mil_usd = convert_local_to_usd(fcast_2010_mil_local, fx_rate)

    # ------------------------------------------------------------------
    # 5) Compute the percentage growth (decline) from 2009 → 2010.
    # ------------------------------------------------------------------
    growth_pct = calculate_growth_rate(hist_2009_mil_usd, fcast_2010_mil_usd)

    # Round per disclosure convention: nearest whole %, display one decimal.
    growth_pct_rounded = round(growth_pct, 0)
    answer = f"{growth_pct_rounded:.1f}%"  # → "-27.0%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to dump final answer")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as fh:
        fh.write(result)
