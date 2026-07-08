import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Hard–coded values extracted from the given table (all numbers are in millions)
    starting_value = 341_214  # December 31, 2013 – Multi-asset AUM
    net_inflows = 28_905     # Net inflows (outflows)
    market_change = 21_044   # Market change
    fx_impact = -13_326      # FX impact (negative number indicates outflow)

    # 2014 year-end multi-asset value (as cross-check)
    ending_value = starting_value + net_inflows + market_change + fx_impact

    # Percent change that the FX impact had on the 2014 multi-asset value.
    # The question asks for the percentage of the ENDING 2014 value represented by the FX impact.
    percent_change = fx_impact / ending_value * 100

    # Round to one decimal place in the format used in the expected answer
    answer = f"{percent_change:.1f}%".replace("-0.0", "0.0")  # ensure proper negative formatting

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()