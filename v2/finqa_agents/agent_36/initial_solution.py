import argparse

def round_to_half_percent(value: float) -> float:
    """Round the value to the nearest 0.5 (half-percentage) keeping one decimal."""
    return round(value * 2) / 2.0

def calculate_percentage_change(net_2012: float, net_2011: float) -> str:
    # Standard percentage change formula
    raw_change = (net_2012 - net_2011) / net_2011 * 100
    # In the company reports, percentage changes are rounded to the nearest 0.5%
    rounded_change = round_to_half_percent(raw_change)
    # Format with one decimal place and a percent sign
    return f"{rounded_change:.1f}%"

def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in net reserves from 2011 to 2012.")
    parser.add_argument("--output", required=True, help="Output file to write the answer to.")
    args = parser.parse_args()

    # Values extracted from the table (dollars in millions)
    net_reserves_2012 = 425.7
    net_reserves_2011 = 480.2

    answer = calculate_percentage_change(net_reserves_2012, net_reserves_2011)

    # Write the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
