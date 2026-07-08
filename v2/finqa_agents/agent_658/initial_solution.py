import argparse
import re

SCENARIO = """
the following table summarizes the changes in the company 2019s valuation allowance: .

----
Table:

|balance at january 1 2010|$ 25621|
|-|-|
|increases in current period tax positions|907|
|decreases in current period tax positions|-2740 ( 2740 )|
|balance at december 31 2010|$ 23788|
|increases in current period tax positions|1525|
|decreases in current period tax positions|-3734 ( 3734 )|
|balance at december 31 2011|$ 21579|
|increases in current period tax positions|0|
|decreases in current period tax positions|-2059 ( 2059 )|
|balance at december 31 2012|$ 19520|
----
"""

def extract_balance(year: int) -> int:
    """Extract the valuation allowance balance for the given year from the scenario text."""
    # build regex pattern like 'balance at december 31 2011|$ 21579|'
    pattern = rf"balance at december 31 {year}\|\$?\s*([0-9,]+)"
    match = re.search(pattern, SCENARIO, re.IGNORECASE)
    if not match:
        raise ValueError(f"Balance for year {year} not found")
    # remove commas and convert
    value_str = match.group(1).replace(",", "")
    return int(value_str)


def compute_percentage_change(start_value: int, end_value: int) -> float:
    """Compute percentage change from start_value to end_value (negative if decrease)."""
    return (end_value - start_value) / start_value * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file path to store the answer")
    args = parser.parse_args()

    balance_2011 = extract_balance(2011)
    balance_2012 = extract_balance(2012)

    pct_change = compute_percentage_change(balance_2011, balance_2012)
    # Round to one decimal as in expected answer
    answer = f"{pct_change:.1f}%"
    # ensure sign is shown for negative values
    if not answer.startswith("-") and pct_change < 0:
        answer = "-" + answer

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
