import argparse
from tools import get_change_in_net_revenue, get_driver_amount

def main():
    parser = argparse.ArgumentParser(description="Compute share of 2004 change attributable to volume/weather driver")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # --- Step-1: retrieve total change in net revenue for 2004 (vs. 2003) ---
    total_change_mn = get_change_in_net_revenue(2004)  # in millions

    # --- Step-2: retrieve the specific driver contribution ---
    vol_weather_mn = get_driver_amount(2004, "volume_weather")  # in millions

    # --- Step-3: compute percentage share ---
    portion_pct = (vol_weather_mn / total_change_mn) * 100

    # Round to one decimal place to match reporting convention
    answer = f"{round(portion_pct, 1)}%"

    # --- Output the result ---
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
