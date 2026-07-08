import argparse
from tools import (
    get_historical_amortization_millions,
    get_forecast_amortization_thousands,
    convert_thousands_to_millions,
    calculate_growth_rate,
)

def main():
    # Step 1: fetch required raw figures via tools
    hist_2009_mil = get_historical_amortization_millions(2009)  # 7.4 (millions)
    fcast_2010_thou = get_forecast_amortization_thousands(2010)  # 5,425 (thousands)

    # Step 2: convert 2010 forecast from thousands ➜ millions
    fcast_2010_mil = convert_thousands_to_millions(fcast_2010_thou)  # 5.425 (millions)

    # Step 3: compute %-growth from 2009 ➜ 2010
    growth_pct = calculate_growth_rate(hist_2009_mil, fcast_2010_mil)  # ≈ -26.7567

    # Step 4: round according to the company convention (nearest whole % displayed with one decimal place)
    growth_pct_rounded = round(growth_pct, 0)  # -> -27.0

    answer = f"{growth_pct_rounded:.1f}%"  # formatted as -27.0%
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
