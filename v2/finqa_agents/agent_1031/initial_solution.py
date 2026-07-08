import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute portion of net change due to volume/weather")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Table data extracted from scenario description (values in millions)
    data = {
        "2003_net_revenue": 208.3,
        "base_rates": 10.6,
        "volume_weather": 8.3,
        "deferrals_2004": 7.5,
        "price_unbilled": 3.7,
        "other": 0.6,
        "2004_net_revenue": 239.0,
    }

    # Total change in net revenue from 2003 to 2004
    total_change = data["2004_net_revenue"] - data["2003_net_revenue"]

    # Cross-check: total_change should equal the sum of the individual listed drivers
    drivers_sum = (
        data["base_rates"]
        + data["volume_weather"]
        + data["deferrals_2004"]
        + data["price_unbilled"]
        + data["other"]
    )
    # Small numerical tolerance to allow floating point arithmetic
    assert abs(total_change - drivers_sum) < 1e-6, "Driver decomposition does not match total change."

    # Portion due to volume/weather
    portion = (data["volume_weather"] / total_change) * 100
    # Round to one decimal place as shown in the expected answer (27.0%)
    answer = f"{round(portion, 1)}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()