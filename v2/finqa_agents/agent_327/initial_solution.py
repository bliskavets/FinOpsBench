import argparse
import re

SCENARIO_TABLE = """
|unrecognized tax benefit 2014january 1 2008|$ 7928|
|-|-|
|ansoft unrecognized tax benefit 2014acquired july 31 2008|3525|
|gross increases 2014tax positions in prior period|2454|
|gross decreases 2014tax positions in prior period|-1572 ( 1572 )|
|gross increases 2014tax positions in current period|2255|
|reductions due to a lapse of the applicable statute of limitations|-1598 ( 1598 )|
|changes due to currency fluctuation|-259 ( 259 )|
|settlements|-317 ( 317 )|
|unrecognized tax benefit 2014december 31 2008|$ 12416|
"""

def extract_amount(pattern: str, table: str) -> int:
    """Extract the first integer amount that follows the pattern inside the markdown table."""
    regex = re.compile(pattern, re.IGNORECASE)
    for line in table.splitlines():
        if regex.search(line):
            # remove everything except digits and minus sign
            digits = re.findall(r"-?\d+", line)
            if digits:
                # We assume the first number found is the amount in thousands
                return int(digits[0])
    raise ValueError(f"Pattern '{pattern}' not found in table.")

def compute_percentage_change(start: int, end: int) -> float:
    return round((end - start) / start * 100, 1)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in unrecognized tax benefits in 2008.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Extract the starting and ending unrecognized tax benefit amounts for 2008
    start_amount = extract_amount(r"january 1 2008", SCENARIO_TABLE)
    end_amount = extract_amount(r"december 31 2008", SCENARIO_TABLE)

    pct_change = compute_percentage_change(start_amount, end_amount)
    answer = f"{pct_change}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
