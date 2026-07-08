import argparse
import re

SCENARIO_TABLE = """
|weighted average fair value of grants|$ 119.10|$ 80.64|$ 119.27|
|expected volatility|32.48% ( 32.48 % )|29.35% ( 29.35 % )|32.18% ( 32.18 % )|
|risk-free interest rate|1.15% ( 1.15 % )|1.07% ( 1.07 % )|1.18% ( 1.18 % )|
"""


def extract_percentage(value_str: str) -> float:
    """Extract the first floating point percentage number from a string."""
    match = re.search(r"([0-9]+\.[0-9]+)", value_str)
    if not match:
        raise ValueError(f"No numeric percentage found in '{value_str}'.")
    return float(match.group(1))


def main(output_path: str):
    # Split the table into rows
    rows = [row.strip() for row in SCENARIO_TABLE.strip().split("\n") if row.strip()]

    # Find the risk-free interest rate row
    risk_row = None
    for row in rows:
        # remove leading and trailing '|'
        cells = [c.strip() for c in row.strip('|').split('|')]
        if cells and cells[0].lower().startswith('risk-free interest rate'):
            risk_row = cells
            break

    if risk_row is None:
        raise RuntimeError("Risk-free interest rate row not found in the table.")

    # According to the given table layout: cells[1] -> 2016, cells[2] -> 2015
    rate_2016_raw = risk_row[1]
    rate_2015_raw = risk_row[2]

    rate_2016 = extract_percentage(rate_2016_raw)
    rate_2015 = extract_percentage(rate_2015_raw)

    variation = abs(rate_2016 - rate_2015)

    # Format variation with two decimal places and a trailing percentage sign as in the expected answer
    answer = f"{variation:.2f}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute variation in risk-free interest rate between 2016 and 2015.")
    parser.add_argument("--output", required=True, help="Path to write the computed answer.")
    args = parser.parse_args()
    main(args.output)
