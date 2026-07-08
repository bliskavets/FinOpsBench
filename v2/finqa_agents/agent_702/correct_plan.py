import argparse

# Import the individual tools that together allow us to reach the answer
from tools import (
    get_revenue_fx_impact,
    get_net_earnings_fx_impact,
    calculate_operating_expense_fx_impact,
)

def main():
    """Compute the 2015 unfavourable FX impact on operating expenses and save it."""
    parser = argparse.ArgumentParser(
        description="Derive the 2015 operating-expense FX impact using the available tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    target_year = 2015

    # 1-st hop: obtain the FX impact that hit revenues in 2015
    revenue_fx_impact = get_revenue_fx_impact(target_year)

    # 2-nd hop: obtain the FX impact that hit net earnings in 2015
    net_earnings_fx_impact = get_net_earnings_fx_impact(target_year)

    # 3-rd hop: combine the two figures to derive the operating-expense impact
    operating_expense_fx_impact = calculate_operating_expense_fx_impact(
        revenue_fx_impact, net_earnings_fx_impact
    )

    # Persist the result as a plain string
    with open(args.output, "w") as fh:
        fh.write(str(operating_expense_fx_impact))


if __name__ == "__main__":
    main()
