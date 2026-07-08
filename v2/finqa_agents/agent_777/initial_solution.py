import argparse
import re

def extract_price(line):
    """Extract the first float number in a line."""
    match = re.search(r"([-+]?[0-9]*\.?[0-9]+)", line)
    if match:
        return float(match.group(1))
    raise ValueError(f"No numeric value found in line: {line}")

# Scenario description copied from the prompt (without the table borders for easier parsing)
SCENARIO_TEXT = """
brent oil prices ( $ /bbl ) ( 1 ) $ 54.12 $ 43.64 $ 52.32
wti oil prices ( $ /bbl ) ( 2 ) 50.80 43.29 48.66
natural gas prices ( $ /mmbtu ) ( 3 ) 2.99 2.52 2.62
"""

def get_prices(text):
    wti_price = None
    gas_price = None
    for line in text.splitlines():
        lower = line.lower()
        if "wti oil prices" in lower and wti_price is None:
            wti_price = extract_price(line)
        elif "natural gas prices" in lower and gas_price is None:
            gas_price = extract_price(line)
    if wti_price is None or gas_price is None:
        raise ValueError("Failed to locate necessary prices in the scenario text")
    return gas_price, wti_price


def compute_percentage(gas, wti):
    return round(gas / wti * 100, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute natural gas prices as a percentage of WTI oil prices for 2017")
    parser.add_argument("--output", required=True, help="Output file path to write the answer")
    args = parser.parse_args()

    gas2017, wti2017 = get_prices(SCENARIO_TEXT)
    pct = compute_percentage(gas2017, wti2017)
    answer = f"{pct:.2f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
